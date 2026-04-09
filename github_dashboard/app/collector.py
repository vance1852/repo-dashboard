"""
数据采集层 - 负责从 GitHub API 获取原始数据
"""
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import httpx
from urllib.parse import quote


class GitHubCollectorError(Exception):
    """GitHub 数据采集异常基类"""
    pass


class RepositoryNotFoundError(GitHubCollectorError):
    """仓库不存在异常"""
    pass


class GitHubAPIError(GitHubCollectorError):
    """GitHub API 调用异常"""
    pass


class GitHubCollector:
    """GitHub 数据采集器"""
    
    BASE_URL = "https://api.github.com"
    
    def __init__(self, token: Optional[str] = None):
        """
        初始化采集器
        
        Args:
            token: GitHub Personal Access Token，用于提高 API 速率限制
        """
        self.token = token or os.getenv("GITHUB_TOKEN")
        self.headers = {
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "GitHub-Dashboard/1.0"
        }
        if self.token:
            self.headers["Authorization"] = f"token {self.token}"
    
    def _make_request(self, endpoint: str) -> Dict[str, Any]:
        """
        发起 HTTP 请求
        
        Args:
            endpoint: API 端点路径
            
        Returns:
            API 响应数据
            
        Raises:
            RepositoryNotFoundError: 仓库不存在
            GitHubAPIError: API 调用失败
        """
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            response = httpx.get(url, headers=self.headers, timeout=30.0)
            
            if response.status_code == 404:
                raise RepositoryNotFoundError(f"Repository not found: {endpoint}")
            elif response.status_code == 403:
                raise GitHubAPIError(f"API rate limit exceeded or access forbidden: {response.text}")
            elif response.status_code != 200:
                raise GitHubAPIError(f"GitHub API error: {response.status_code} - {response.text}")
            
            return response.json()
        except httpx.RequestError as e:
            raise GitHubAPIError(f"Request failed: {str(e)}")
    
    def get_commits(self, owner: str, repo: str, since: Optional[datetime] = None) -> List[Dict[str, Any]]:
        """
        获取仓库的 commits
        
        Args:
            owner: 仓库所有者
            repo: 仓库名称
            since: 只获取该时间之后的 commits
            
        Returns:
            commits 列表
        """
        encoded_owner = quote(owner, safe='')
        encoded_repo = quote(repo, safe='')
        
        params = []
        if since:
            params.append(f"since={since.isoformat()}")
        params.append("per_page=100")
        
        query_string = "&".join(params)
        endpoint = f"/repos/{encoded_owner}/{encoded_repo}/commits?{query_string}"
        
        commits = self._make_request(endpoint)
        
        if not isinstance(commits, list):
            return []
        
        return commits
    
    def get_issues(self, owner: str, repo: str, state: str = "all") -> List[Dict[str, Any]]:
        """
        获取仓库的 issues
        
        Args:
            owner: 仓库所有者
            repo: 仓库名称
            state: 状态筛选 (open/closed/all)
            
        Returns:
            issues 列表
        """
        encoded_owner = quote(owner, safe='')
        encoded_repo = quote(repo, safe='')
        
        endpoint = f"/repos/{encoded_owner}/{encoded_repo}/issues?state={state}&per_page=100"
        
        issues = self._make_request(endpoint)
        
        if not isinstance(issues, list):
            return []
        
        # 过滤掉 PR，只保留真正的 issues
        return [issue for issue in issues if "pull_request" not in issue]
    
    def get_pull_requests(self, owner: str, repo: str, state: str = "all", per_page: int = 10) -> List[Dict[str, Any]]:
        """
        获取仓库的 pull requests
        
        Args:
            owner: 仓库所有者
            repo: 仓库名称
            state: 状态筛选 (open/closed/all)
            per_page: 每页数量
            
        Returns:
            pull requests 列表
        """
        encoded_owner = quote(owner, safe='')
        encoded_repo = quote(repo, safe='')
        
        endpoint = f"/repos/{encoded_owner}/{encoded_repo}/pulls?state={state}&sort=updated&direction=desc&per_page={per_page}"
        
        prs = self._make_request(endpoint)
        
        if not isinstance(prs, list):
            return []
        
        return prs
    
    def get_repo_info(self, owner: str, repo: str) -> Dict[str, Any]:
        """
        获取仓库基本信息
        
        Args:
            owner: 仓库所有者
            repo: 仓库名称
            
        Returns:
            仓库信息
        """
        encoded_owner = quote(owner, safe='')
        encoded_repo = quote(repo, safe='')
        
        endpoint = f"/repos/{encoded_owner}/{encoded_repo}"
        
        return self._make_request(endpoint)


def collect_commit_data(owner: str, repo: str, days: int = 30) -> List[Dict[str, Any]]:
    """
    采集最近 N 天的 commit 数据
    
    Args:
        owner: 仓库所有者
        repo: 仓库名称
        days: 天数
        
    Returns:
        commit 数据列表
    """
    collector = GitHubCollector()
    since = datetime.now() - timedelta(days=days)
    commits = collector.get_commits(owner, repo, since)
    
    result = []
    for commit in commits:
        if isinstance(commit, dict):
            commit_data = commit.get("commit", {})
            author_info = commit_data.get("author", {})
            result.append({
                "sha": commit.get("sha", ""),
                "date": author_info.get("date", ""),
                "message": commit_data.get("message", "")
            })
    
    return result


def collect_issues_data(owner: str, repo: str) -> Dict[str, int]:
    """
    采集 issues 数据
    
    Args:
        owner: 仓库所有者
        repo: 仓库名称
        
    Returns:
        open 和 closed issues 数量
    """
    collector = GitHubCollector()
    
    open_issues = collector.get_issues(owner, repo, state="open")
    closed_issues = collector.get_issues(owner, repo, state="closed")
    
    return {
        "open_count": len(open_issues),
        "closed_count": len(closed_issues)
    }


def collect_pull_requests_data(owner: str, repo: str, limit: int = 10) -> List[Dict[str, Any]]:
    """
    采集最近 N 个 PR 的数据
    
    Args:
        owner: 仓库所有者
        repo: 仓库名称
        limit: 数量限制
        
    Returns:
        PR 数据列表
    """
    collector = GitHubCollector()
    prs = collector.get_pull_requests(owner, repo, state="closed", per_page=limit)
    
    result = []
    for pr in prs[:limit]:
        if isinstance(pr, dict):
            result.append({
                "number": pr.get("number"),
                "title": pr.get("title", ""),
                "created_at": pr.get("created_at", ""),
                "merged_at": pr.get("merged_at"),
                "state": pr.get("state", "")
            })
    
    return result
