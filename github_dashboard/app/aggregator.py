"""
聚合计算层 - 负责将原始数据加工为业务数据
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from collections import defaultdict


class AggregatorError(Exception):
    """聚合计算异常基类"""
    pass


class InsufficientDataError(AggregatorError):
    """数据不足异常"""
    pass


def aggregate_commits_by_week(commits: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    按周聚合 commit 频率
    
    Args:
        commits: commit 数据列表
        
    Returns:
        每周的 commit 数量列表
    """
    if not commits:
        return []
    
    week_counts = defaultdict(int)
    
    for commit in commits:
        date_str = commit.get("date", "")
        if not date_str:
            continue
            
        try:
            commit_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            # 计算所在周的开始日期（周一）
            week_start = commit_date - timedelta(days=commit_date.weekday())
            week_key = week_start.strftime("%Y-%m-%d")
            week_counts[week_key] += 1
        except (ValueError, TypeError):
            continue
    
    # 转换为列表并按日期排序
    result = [
        {"week_start": week, "count": count}
        for week, count in sorted(week_counts.items())
    ]
    
    return result


def aggregate_issues_status(issues_data: Dict[str, int]) -> Dict[str, Any]:
    """
    聚合 issues 状态数据
    
    Args:
        issues_data: {"open_count": int, "closed_count": int}
        
    Returns:
        聚合后的 issues 数据
    """
    open_count = issues_data.get("open_count", 0)
    closed_count = issues_data.get("closed_count", 0)
    total = open_count + closed_count
    
    return {
        "open": open_count,
        "closed": closed_count,
        "total": total,
        "open_percentage": round(open_count / total * 100, 2) if total > 0 else 0,
        "closed_percentage": round(closed_count / total * 100, 2) if total > 0 else 0
    }


def calculate_pr_merge_time(pr: Dict[str, Any]) -> Optional[float]:
    """
    计算单个 PR 的合并耗时（小时）
    
    Args:
        pr: PR 数据
        
    Returns:
        合并耗时（小时），如果未合并则返回 None
    """
    created_at_str = pr.get("created_at", "")
    merged_at_str = pr.get("merged_at", "")
    
    if not created_at_str or not merged_at_str:
        return None
    
    try:
        created_at = datetime.fromisoformat(created_at_str.replace('Z', '+00:00'))
        merged_at = datetime.fromisoformat(merged_at_str.replace('Z', '+00:00'))
        
        delta = merged_at - created_at
        hours = delta.total_seconds() / 3600
        
        return round(hours, 2)
    except (ValueError, TypeError):
        return None


def aggregate_pr_merge_times(pull_requests: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    聚合 PR 合并耗时数据
    
    Args:
        pull_requests: PR 数据列表
        
    Returns:
        每个 PR 的合并耗时
    """
    result = []
    
    for pr in pull_requests:
        number = pr.get("number")
        hours = calculate_pr_merge_time(pr)
        
        result.append({
            "pr_number": number,
            "title": pr.get("title", ""),
            "merge_time_hours": hours,
            "created_at": pr.get("created_at", ""),
            "merged_at": pr.get("merged_at", "")
        })
    
    return result


def calculate_average_merge_time(pull_requests: List[Dict[str, Any]]) -> Optional[float]:
    """
    计算最近 N 个已合并 PR 的平均合并耗时
    
    Args:
        pull_requests: PR 数据列表
        
    Returns:
        平均合并耗时（小时），如果没有已合并的 PR 则返回 None
    """
    merge_times = []
    
    for pr in pull_requests:
        hours = calculate_pr_merge_time(pr)
        if hours is not None:
            merge_times.append(hours)
    
    if not merge_times:
        return None
    
    return round(sum(merge_times) / len(merge_times), 2)


def get_pr_merge_summary(pull_requests: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    获取 PR 合并统计摘要
    
    Args:
        pull_requests: PR 数据列表
        
    Returns:
        统计摘要
    """
    merged_prs = []
    unmerged_prs = []
    
    for pr in pull_requests:
        hours = calculate_pr_merge_time(pr)
        if hours is not None:
            merged_prs.append({
                "pr_number": pr.get("number"),
                "merge_time_hours": hours
            })
        else:
            unmerged_prs.append(pr.get("number"))
    
    avg_time = calculate_average_merge_time(pull_requests)
    
    return {
        "total_prs": len(pull_requests),
        "merged_prs": len(merged_prs),
        "unmerged_prs": len(unmerged_prs),
        "average_merge_time_hours": avg_time,
        "prs_detail": merged_prs
    }


def process_repository_data(
    commits: List[Dict[str, Any]],
    issues_data: Dict[str, int],
    pull_requests: List[Dict[str, Any]]
) -> Dict[str, Any]:
    """
    处理完整的仓库数据
    
    Args:
        commits: commit 数据列表
        issues_data: issues 数据
        pull_requests: PR 数据列表
        
    Returns:
        处理后的完整数据
    """
    commits_by_week = aggregate_commits_by_week(commits)
    issues_status = aggregate_issues_status(issues_data)
    pr_merge_data = aggregate_pr_merge_times(pull_requests)
    pr_summary = get_pr_merge_summary(pull_requests)
    
    return {
        "commits": {
            "by_week": commits_by_week,
            "total": len(commits)
        },
        "issues": issues_status,
        "pull_requests": {
            "summary": pr_summary,
            "detail": pr_merge_data
        }
    }
