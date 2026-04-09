import pytest
from unittest.mock import patch, AsyncMock, MagicMock
import httpx

from backend.collector import Collector, GitHubAPIError, RepositoryNotFoundError


class TestCollector:
    @pytest.fixture
    def collector(self):
        return Collector()

    @pytest.mark.asyncio
    async def test_fetch_commits_success(self, collector):
        mock_commits = [
            {
                "sha": "abc123",
                "commit": {
                    "author": {
                        "date": "2024-01-15T10:30:00Z"
                    }
                }
            }
        ]
        
        with patch.object(collector, '_make_request', AsyncMock(return_value=mock_commits)) as mock_make_request:
            commits = await collector.fetch_commits("owner", "repo")
            
            assert len(commits) == 1
            assert commits[0]["sha"] == "abc123"
            mock_make_request.assert_called_once()

    @pytest.mark.asyncio
    async def test_fetch_commits_empty_data(self, collector):
        with patch.object(collector, '_make_request', AsyncMock(return_value=[])):
            commits = await collector.fetch_commits("owner", "repo")
            
            assert commits == []

    @pytest.mark.asyncio
    async def test_fetch_commits_repo_not_found(self, collector):
        with patch.object(collector, '_make_request', AsyncMock(side_effect=RepositoryNotFoundError("Not Found"))):
            with pytest.raises(RepositoryNotFoundError):
                await collector.fetch_commits("owner", "nonexistent")

    @pytest.mark.asyncio
    async def test_fetch_commits_http_error(self, collector):
        with patch.object(collector, '_make_request', AsyncMock(side_effect=GitHubAPIError("HTTP Error"))):
            with pytest.raises(GitHubAPIError):
                await collector.fetch_commits("owner", "repo")

    @pytest.mark.asyncio
    async def test_fetch_issues_count_success(self, collector):
        async def mock_make_request_side_effect(*args, **kwargs):
            return {"total_count": 50}
            
        with patch.object(collector, '_make_request', AsyncMock(side_effect=mock_make_request_side_effect)):
            result = await collector.fetch_issues_count("owner", "repo")
            
            assert result["open"] == 50
            assert result["closed"] == 50

    @pytest.mark.asyncio
    async def test_fetch_recent_prs_only_merged_prs(self, collector):
        mock_prs = [
            {"number": 1, "merged_at": "2024-01-15T10:30:00Z", "created_at": "2024-01-14T10:30:00Z"},
            {"number": 2, "merged_at": None, "created_at": "2024-01-14T10:30:00Z"},
            {"number": 3, "merged_at": "2024-01-13T10:30:00Z", "created_at": "2024-01-12T10:30:00Z"}
        ]
        
        with patch.object(collector, '_make_request', AsyncMock(side_effect=[mock_prs, []])):
            prs = await collector.fetch_recent_prs("owner", "repo")
            
            assert len(prs) == 2
            assert all(pr.get("merged_at") for pr in prs)
