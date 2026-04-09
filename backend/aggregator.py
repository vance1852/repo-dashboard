from datetime import datetime, timezone
from typing import List, Dict, Any


class Aggregator:
    @staticmethod
    def aggregate_commits_by_week(commits: List[Dict[str, Any]]) -> Dict[str, int]:
        if not commits:
            return {"week_1": 0, "week_2": 0, "week_3": 0, "week_4": 0}
            
        now = datetime.now(timezone.utc)
        week_counts = {0: 0, 1: 0, 2: 0, 3: 0}
        
        for commit in commits:
            commit_date_str = commit.get("commit", {}).get("author", {}).get("date")
            if not commit_date_str:
                continue
            try:
                commit_date = datetime.fromisoformat(commit_date_str.replace("Z", "+00:00"))
                days_ago = (now - commit_date).days
                week_index = min(3, days_ago // 7)
                if week_index < 4:
                    week_counts[week_index] += 1
            except (ValueError, TypeError):
                continue
                
        return {
            "week_1": week_counts[0],
            "week_2": week_counts[1],
            "week_3": week_counts[2],
            "week_4": week_counts[3]
        }

    @staticmethod
    def aggregate_issues_ratio(issues_count: Dict[str, int]) -> Dict[str, int]:
        if not issues_count:
            return {"open": 0, "closed": 0}
        return {
            "open": issues_count.get("open", 0),
            "closed": issues_count.get("closed", 0)
        }

    @staticmethod
    def aggregate_pr_merge_times(prs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        if not prs:
            return [{"pr_number": f"PR_{i+1}", "merge_hours": 0} for i in range(10)]
            
        result = []
        for i, pr in enumerate(prs):
            created_str = pr.get("created_at")
            merged_str = pr.get("merged_at")
            
            if not created_str or not merged_str:
                merge_hours = 0
            else:
                try:
                    created_at = datetime.fromisoformat(created_str.replace("Z", "+00:00"))
                    merged_at = datetime.fromisoformat(merged_str.replace("Z", "+00:00"))
                    time_diff = merged_at - created_at
                    merge_hours = round(time_diff.total_seconds() / 3600, 2)
                except (ValueError, TypeError):
                    merge_hours = 0
                    
            result.append({
                "pr_number": f"PR_{i+1}",
                "merge_hours": merge_hours
            })
            
        while len(result) < 10:
            result.append({
                "pr_number": f"PR_{len(result)+1}",
                "merge_hours": 0
            })
            
        return result[:10]
