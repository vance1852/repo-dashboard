import httpx
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional


class GitHubCollector:
    BASE_URL = "https://api.github.com"

    def __init__(self, token: Optional[str] = None):
        self.token = token
        self.headers = {}
        if token:
            self.headers["Authorization"] = f"token {token}"

    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
        url = f"{self.BASE_URL}{endpoint}"
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers, params=params)
            if response.status_code == 404:
                raise ValueError("Repository not found")
            response.raise_for_status()
            return response.json()

    async def get_commits(self, owner: str, repo: str, days: int = 30) -> List[Dict]:
        since = (datetime.now() - timedelta(days=days)).isoformat()
        endpoint = f"/repos/{owner}/{repo}/commits"
        params = {"since": since, "per_page": 100}
        return await self._make_request(endpoint, params)

    async def get_issues(self, owner: str, repo: str) -> Dict[str, int]:
        endpoint = f"/repos/{owner}/{repo}"
        repo_data = await self._make_request(endpoint)
        return {
            "open": repo_data.get("open_issues_count", 0),
            "closed": 0  
        }

    async def get_closed_issues_count(self, owner: str, repo: str) -> int:
        endpoint = f"/search/issues"
        query = f"repo:{owner}/{repo} is:issue is:closed"
        params = {"q": query, "per_page": 1}
        result = await self._make_request(endpoint, params)
        return result.get("total_count", 0)

    async def get_pull_requests(self, owner: str, repo: str, count: int = 10) -> List[Dict]:
        endpoint = f"/repos/{owner}/{repo}/pulls"
        params = {"state": "closed", "sort": "updated", "direction": "desc", "per_page": count}
        return await self._make_request(endpoint, params)
