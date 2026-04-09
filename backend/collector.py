import httpx
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional


GITHUB_API_BASE = "https://api.github.com"


class GitHubAPIError(Exception):
    pass


class RepositoryNotFoundError(GitHubAPIError):
    pass


class Collector:
    def __init__(self, token: Optional[str] = None):
        self.token = token
        self.headers = {}
        if token:
            self.headers["Authorization"] = f"token {token}"

    async def _make_request(self, url: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        async with httpx.AsyncClient() as client:
            try:
                response = await client.get(
                    url,
                    headers=self.headers,
                    params=params,
                    timeout=30
                )
                if response.status_code == 404:
                    raise RepositoryNotFoundError(f"Repository not found: {url}")
                response.raise_for_status()
                return response.json()
            except httpx.HTTPError as e:
                raise GitHubAPIError(f"HTTP error: {str(e)}") from e

    async def fetch_commits(self, owner: str, repo: str, days: int = 30) -> List[Dict[str, Any]]:
        since = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/commits"
        params = {"since": since, "per_page": 100}
        
        all_commits = []
        page = 1
        while True:
            params["page"] = page
            commits = await self._make_request(url, params)
            if not commits:
                break
            all_commits.extend(commits)
            if len(commits) < 100:
                break
            page += 1
            
        return all_commits

    async def fetch_issues_count(self, owner: str, repo: str) -> Dict[str, int]:
        open_url = f"{GITHUB_API_BASE}/search/issues"
        closed_url = f"{GITHUB_API_BASE}/search/issues"
        
        open_query = f"repo:{owner}/{repo} is:issue is:open"
        closed_query = f"repo:{owner}/{repo} is:issue is:closed"
        
        open_result = await self._make_request(open_url, {"q": open_query})
        closed_result = await self._make_request(closed_url, {"q": closed_query})
        
        return {
            "open": open_result.get("total_count", 0),
            "closed": closed_result.get("total_count", 0)
        }

    async def fetch_recent_prs(self, owner: str, repo: str, count: int = 10) -> List[Dict[str, Any]]:
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/pulls"
        params = {
            "state": "closed",
            "sort": "updated",
            "direction": "desc",
            "per_page": count
        }
        
        prs = await self._make_request(url, params)
        merged_prs = [pr for pr in prs if pr.get("merged_at")]
        
        while len(merged_prs) < count:
            params["page"] = params.get("page", 1) + 1
            more_prs = await self._make_request(url, params)
            if not more_prs:
                break
            merged_prs.extend([pr for pr in more_prs if pr.get("merged_at")])
            if len(more_prs) < params["per_page"]:
                break
                
        return merged_prs[:count]
