"""
API 路由层 - 提供 RESTful API 端点
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field

from app.collector import (
    collect_commit_data,
    collect_issues_data,
    collect_pull_requests_data,
    GitHubCollectorError,
    RepositoryNotFoundError,
    GitHubAPIError
)
from app.aggregator import (
    aggregate_commits_by_week,
    aggregate_issues_status,
    aggregate_pr_merge_times,
    calculate_average_merge_time
)


router = APIRouter()


class CommitFrequencyResponse(BaseModel):
    """Commit 频率响应模型"""
    owner: str = Field(..., description="仓库所有者")
    repo: str = Field(..., description="仓库名称")
    weeks: list = Field(..., description="每周 commit 数量")
    total_commits: int = Field(..., description="总 commit 数量")


class IssuesStatusResponse(BaseModel):
    """Issues 状态响应模型"""
    owner: str = Field(..., description="仓库所有者")
    repo: str = Field(..., description="仓库名称")
    open: int = Field(..., description="Open issues 数量")
    closed: int = Field(..., description="Closed issues 数量")
    total: int = Field(..., description="总 issues 数量")
    open_percentage: float = Field(..., description="Open issues 百分比")
    closed_percentage: float = Field(..., description="Closed issues 百分比")


class PRMergeTimeItem(BaseModel):
    """单个 PR 合并耗时项"""
    pr_number: int = Field(..., description="PR 编号")
    title: str = Field(..., description="PR 标题")
    merge_time_hours: Optional[float] = Field(None, description="合并耗时（小时）")


class PRMergeTimeResponse(BaseModel):
    """PR 合并耗时响应模型"""
    owner: str = Field(..., description="仓库所有者")
    repo: str = Field(..., description="仓库名称")
    prs: list = Field(..., description="PR 合并耗时列表")
    average_merge_time_hours: Optional[float] = Field(None, description="平均合并耗时（小时）")
    total_prs: int = Field(..., description="PR 总数")
    merged_prs: int = Field(..., description="已合并 PR 数量")


class ErrorResponse(BaseModel):
    """错误响应模型"""
    detail: str = Field(..., description="错误详情")


@router.get(
    "/commits/frequency",
    response_model=CommitFrequencyResponse,
    responses={
        404: {"model": ErrorResponse, "description": "仓库不存在"},
        500: {"model": ErrorResponse, "description": "服务器内部错误"}
    },
    summary="获取 Commit 周频率",
    description="获取指定仓库最近 30 天的 commit 频率，按周聚合"
)
async def get_commit_frequency(
    owner: str = Query(..., description="仓库所有者，如 facebook"),
    repo: str = Query(..., description="仓库名称，如 react")
):
    """
    获取仓库最近 30 天的 commit 频率（按周聚合）
    
    - **owner**: 仓库所有者（如 facebook）
    - **repo**: 仓库名称（如 react）
    """
    try:
        commits = collect_commit_data(owner, repo, days=30)
        weeks = aggregate_commits_by_week(commits)
        
        return CommitFrequencyResponse(
            owner=owner,
            repo=repo,
            weeks=weeks,
            total_commits=len(commits)
        )
    except RepositoryNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except GitHubAPIError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get(
    "/issues/status",
    response_model=IssuesStatusResponse,
    responses={
        404: {"model": ErrorResponse, "description": "仓库不存在"},
        500: {"model": ErrorResponse, "description": "服务器内部错误"}
    },
    summary="获取 Issues 状态统计",
    description="获取指定仓库当前 open 和 closed issues 的数量及比例"
)
async def get_issues_status(
    owner: str = Query(..., description="仓库所有者，如 facebook"),
    repo: str = Query(..., description="仓库名称，如 react")
):
    """
    获取仓库当前 open 和 closed issues 数量
    
    - **owner**: 仓库所有者（如 facebook）
    - **repo**: 仓库名称（如 react）
    """
    try:
        issues_data = collect_issues_data(owner, repo)
        status = aggregate_issues_status(issues_data)
        
        return IssuesStatusResponse(
            owner=owner,
            repo=repo,
            open=status["open"],
            closed=status["closed"],
            total=status["total"],
            open_percentage=status["open_percentage"],
            closed_percentage=status["closed_percentage"]
        )
    except RepositoryNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except GitHubAPIError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.get(
    "/pull-requests/merge-time",
    response_model=PRMergeTimeResponse,
    responses={
        404: {"model": ErrorResponse, "description": "仓库不存在"},
        500: {"model": ErrorResponse, "description": "服务器内部错误"}
    },
    summary="获取 PR 平均合并耗时",
    description="获取指定仓库最近 10 个 PR 的合并耗时统计"
)
async def get_pr_merge_time(
    owner: str = Query(..., description="仓库所有者，如 facebook"),
    repo: str = Query(..., description="仓库名称，如 react"),
    limit: int = Query(10, ge=1, le=100, description="PR 数量限制")
):
    """
    获取仓库最近 N 个 PR 的平均合并耗时
    
    - **owner**: 仓库所有者（如 facebook）
    - **repo**: 仓库名称（如 react）
    - **limit**: 获取的 PR 数量（默认 10，最大 100）
    """
    try:
        prs = collect_pull_requests_data(owner, repo, limit=limit)
        pr_merge_data = aggregate_pr_merge_times(prs)
        avg_time = calculate_average_merge_time(prs)
        
        merged_count = sum(1 for pr in pr_merge_data if pr["merge_time_hours"] is not None)
        
        return PRMergeTimeResponse(
            owner=owner,
            repo=repo,
            prs=pr_merge_data,
            average_merge_time_hours=avg_time,
            total_prs=len(pr_merge_data),
            merged_prs=merged_count
        )
    except RepositoryNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except GitHubAPIError as e:
        raise HTTPException(status_code=500, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
