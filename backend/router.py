from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from .collector import GitHubCollector
from .aggregator import DataAggregator

router = APIRouter()
collector = GitHubCollector()
aggregator = DataAggregator(collector)


class RepoRequest(BaseModel):
    owner: str
    repo: str


@router.post("/api/commits")
async def commit_frequency(request: RepoRequest):
    try:
        data = await aggregator.get_commit_frequency(request.owner, request.repo)
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/api/issues")
async def issue_counts(request: RepoRequest):
    try:
        data = await aggregator.get_issue_counts(request.owner, request.repo)
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")


@router.post("/api/prs")
async def pr_merge_times(request: RepoRequest):
    try:
        data = await aggregator.get_pr_merge_times(request.owner, request.repo)
        return data
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Internal server error: {str(e)}")
