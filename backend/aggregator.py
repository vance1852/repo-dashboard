from datetime import datetime
from typing import List, Dict, Any
from .collector import GitHubCollector


class DataAggregator:
    def __init__(self, collector: GitHubCollector):
        self.collector = collector

    async def get_commit_frequency(self, owner: str, repo: str) -> Dict[str, Any]:
        commits = await self.collector.get_commits(owner, repo)
        weeks = {}
        for commit in commits:
            commit_date = datetime.fromisoformat(commit["commit"]["author"]["date"].replace("Z", "+00:00"))
            week_key = commit_date.strftime("%Y-%W")
            if week_key not in weeks:
                weeks[week_key] = 0
            weeks[week_key] += 1
        sorted_weeks = sorted(weeks.items(), key=lambda x: x[0])
        return {
            "weeks": [week for week, count in sorted_weeks],
            "commits": [count for week, count in sorted_weeks]
        }

    async def get_issue_counts(self, owner: str, repo: str) -> Dict[str, int]:
        basic_issues = await self.collector.get_issues(owner, repo)
        closed_count = await self.collector.get_closed_issues_count(owner, repo)
        return {
            "open": basic_issues["open"],
            "closed": closed_count
        }

    async def get_pr_merge_times(self, owner: str, repo: str) -> Dict[str, Any]:
        prs = await self.collector.get_pull_requests(owner, repo)
        merge_times = []
        pr_numbers = []
        for pr in prs:
            if pr.get("merged_at"):
                created_at = datetime.fromisoformat(pr["created_at"].replace("Z", "+00:00"))
                merged_at = datetime.fromisoformat(pr["merged_at"].replace("Z", "+00:00"))
                hours = (merged_at - created_at).total_seconds() / 3600
                merge_times.append(round(hours, 2))
                pr_numbers.append(str(pr["number"]))
        avg_time = round(sum(merge_times) / len(merge_times), 2) if merge_times else 0
        return {
            "pr_numbers": pr_numbers,
            "merge_times": merge_times,
            "average": avg_time
        }
