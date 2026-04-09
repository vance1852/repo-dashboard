"""
Collector 模块单元测试
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
import httpx

from app.collector import (
    GitHubCollector,
    GitHubCollectorError,
    RepositoryNotFoundError,
    GitHubAPIError,
    collect_commit_data,
    collect_issues_data,
    collect_pull_requests_data
)


class TestGitHubCollector:
    """GitHubCollector 测试类"""
    
    def test_init_without_token(self):
        """测试无 token 初始化"""
        collector = GitHubCollector()
        assert collector.token is None
        assert "Authorization" not in collector.headers
    
    def test_init_with_token(self):
        """测试带 token 初始化"""
        collector = GitHubCollector(token="test_token")
        assert collector.token == "test_token"
        assert collector.headers["Authorization"] == "token test_token"
    
    @patch.dict('os.environ', {'GITHUB_TOKEN': 'env_token'})
    def test_init_with_env_token(self):
        """测试从环境变量读取 token"""
        collector = GitHubCollector()
        assert collector.token == "env_token"
        assert collector.headers["Authorization"] == "token env_token"
    
    @patch('httpx.get')
    def test_make_request_success(self, mock_get):
        """测试正常请求"""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"test": "data"}
        mock_get.return_value = mock_response
        
        collector = GitHubCollector()
        result = collector._make_request("/test")
        
        assert result == {"test": "data"}
        mock_get.assert_called_once()
    
    @patch('httpx.get')
    def test_make_request_404(self, mock_get):
        """测试仓库不存在异常"""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_get.return_value = mock_response
        
        collector = GitHubCollector()
        with pytest.raises(RepositoryNotFoundError) as exc_info:
            collector._make_request("/repos/nonexistent/repo")
        
        assert "Repository not found" in str(exc_info.value)
    
    @patch('httpx.get')
    def test_make_request_403(self, mock_get):
        """测试 API 速率限制异常"""
        mock_response = Mock()
        mock_response.status_code = 403
        mock_response.text = "API rate limit exceeded"
        mock_get.return_value = mock_response
        
        collector = GitHubCollector()
        with pytest.raises(GitHubAPIError) as exc_info:
            collector._make_request("/test")
        
        assert "rate limit" in str(exc_info.value).lower()
    
    @patch('httpx.get')
    def test_make_request_500(self, mock_get):
        """测试服务器错误异常"""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        mock_get.return_value = mock_response
        
        collector = GitHubCollector()
        with pytest.raises(GitHubAPIError) as exc_info:
            collector._make_request("/test")
        
        assert "GitHub API error" in str(exc_info.value)
    
    @patch('httpx.get')
    def test_make_request_network_error(self, mock_get):
        """测试网络错误异常"""
        mock_get.side_effect = httpx.RequestError("Connection failed")
        
        collector = GitHubCollector()
        with pytest.raises(GitHubAPIError) as exc_info:
            collector._make_request("/test")
        
        assert "Request failed" in str(exc_info.value)
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_commits_success(self, mock_request):
        """测试获取 commits 正常路径"""
        mock_request.return_value = [
            {
                "sha": "abc123",
                "commit": {
                    "author": {"date": "2024-01-15T10:00:00Z"},
                    "message": "Test commit"
                }
            }
        ]
        
        collector = GitHubCollector()
        since = datetime.now() - timedelta(days=7)
        commits = collector.get_commits("owner", "repo", since)
        
        assert len(commits) == 1
        assert commits[0]["sha"] == "abc123"
        mock_request.assert_called_once()
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_commits_empty_response(self, mock_request):
        """测试获取 commits 返回空数据"""
        mock_request.return_value = []
        
        collector = GitHubCollector()
        commits = collector.get_commits("owner", "repo")
        
        assert commits == []
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_commits_invalid_response(self, mock_request):
        """测试获取 commits 返回非列表数据"""
        mock_request.return_value = {"error": "invalid"}
        
        collector = GitHubCollector()
        commits = collector.get_commits("owner", "repo")
        
        assert commits == []
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_issues_success(self, mock_request):
        """测试获取 issues 正常路径"""
        mock_request.return_value = [
            {"number": 1, "title": "Bug report", "state": "open"},
            {"number": 2, "title": "Feature request", "state": "open"}
        ]
        
        collector = GitHubCollector()
        issues = collector.get_issues("owner", "repo", state="open")
        
        assert len(issues) == 2
        assert issues[0]["number"] == 1
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_issues_filter_prs(self, mock_request):
        """测试过滤 PR 数据"""
        mock_request.return_value = [
            {"number": 1, "title": "Issue", "state": "open"},
            {"number": 2, "title": "PR", "state": "open", "pull_request": {}}
        ]
        
        collector = GitHubCollector()
        issues = collector.get_issues("owner", "repo")
        
        assert len(issues) == 1
        assert issues[0]["number"] == 1
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_pull_requests_success(self, mock_request):
        """测试获取 PR 正常路径"""
        mock_request.return_value = [
            {
                "number": 1,
                "title": "Test PR",
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z",
                "state": "closed"
            }
        ]
        
        collector = GitHubCollector()
        prs = collector.get_pull_requests("owner", "repo", state="closed", per_page=10)
        
        assert len(prs) == 1
        assert prs[0]["number"] == 1
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_pull_requests_empty(self, mock_request):
        """测试获取 PR 返回空数据"""
        mock_request.return_value = []
        
        collector = GitHubCollector()
        prs = collector.get_pull_requests("owner", "repo")
        
        assert prs == []
    
    @patch.object(GitHubCollector, '_make_request')
    def test_get_repo_info_success(self, mock_request):
        """测试获取仓库信息"""
        mock_request.return_value = {
            "name": "test-repo",
            "full_name": "owner/test-repo",
            "stargazers_count": 100
        }
        
        collector = GitHubCollector()
        info = collector.get_repo_info("owner", "repo")
        
        assert info["name"] == "test-repo"


class TestCollectFunctions:
    """采集函数测试类"""
    
    @patch.object(GitHubCollector, 'get_commits')
    def test_collect_commit_data_success(self, mock_get_commits):
        """测试采集 commit 数据正常路径"""
        mock_get_commits.return_value = [
            {
                "sha": "abc123",
                "commit": {
                    "author": {"date": "2024-01-15T10:00:00Z"},
                    "message": "Test commit"
                }
            }
        ]
        
        result = collect_commit_data("owner", "repo", days=30)
        
        assert len(result) == 1
        assert result[0]["sha"] == "abc123"
        assert result[0]["date"] == "2024-01-15T10:00:00Z"
        mock_get_commits.assert_called_once()
    
    @patch.object(GitHubCollector, 'get_commits')
    def test_collect_commit_data_empty(self, mock_get_commits):
        """测试采集 commit 数据返回空"""
        mock_get_commits.return_value = []
        
        result = collect_commit_data("owner", "repo")
        
        assert result == []
    
    @patch.object(GitHubCollector, 'get_issues')
    def test_collect_issues_data_success(self, mock_get_issues):
        """测试采集 issues 数据正常路径"""
        mock_get_issues.side_effect = [
            [{"number": 1}, {"number": 2}],  # open
            [{"number": 3}]  # closed
        ]
        
        result = collect_issues_data("owner", "repo")
        
        assert result["open_count"] == 2
        assert result["closed_count"] == 1
    
    @patch.object(GitHubCollector, 'get_issues')
    def test_collect_issues_data_zero(self, mock_get_issues):
        """测试采集 issues 数据为零"""
        mock_get_issues.side_effect = [[], []]
        
        result = collect_issues_data("owner", "repo")
        
        assert result["open_count"] == 0
        assert result["closed_count"] == 0
    
    @patch.object(GitHubCollector, 'get_pull_requests')
    def test_collect_pull_requests_data_success(self, mock_get_prs):
        """测试采集 PR 数据正常路径"""
        mock_get_prs.return_value = [
            {
                "number": 1,
                "title": "Test PR",
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z",
                "state": "closed"
            }
        ]
        
        result = collect_pull_requests_data("owner", "repo", limit=10)
        
        assert len(result) == 1
        assert result[0]["number"] == 1
        assert result[0]["merged_at"] == "2024-01-16T10:00:00Z"
    
    @patch.object(GitHubCollector, 'get_pull_requests')
    def test_collect_pull_requests_data_unmerged(self, mock_get_prs):
        """测试采集未合并 PR 数据"""
        mock_get_prs.return_value = [
            {
                "number": 1,
                "title": "Unmerged PR",
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": None,
                "state": "open"
            }
        ]
        
        result = collect_pull_requests_data("owner", "repo")
        
        assert len(result) == 1
        assert result[0]["merged_at"] is None
    
    @patch.object(GitHubCollector, 'get_pull_requests')
    def test_collect_pull_requests_data_empty(self, mock_get_prs):
        """测试采集 PR 数据返回空"""
        mock_get_prs.return_value = []
        
        result = collect_pull_requests_data("owner", "repo")
        
        assert result == []
