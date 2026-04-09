import pytest
from unittest.mock import patch, AsyncMock
from backend.collector import GitHubCollector


class TestGitHubCollector:
    @pytest.mark.asyncio
    async def test_get_commits_success(self):
        collector = GitHubCollector()
        mock_response = [
            {"commit": {"author": {"date": "2024-01-15T10:00:00Z"}}},
            {"commit": {"author": {"date": "2024-01-16T11:00:00Z"}}}
        ]
        with patch.object(collector, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = mock_response
            result = await collector.get_commits("owner", "repo")
            assert len(result) == 2
            mock_req.assert_called_once()
            assert "/repos/owner/repo/commits" in mock_req.call_args[0][0]

    @pytest.mark.asyncio
    async def test_repo_not_found_raises_error(self):
        collector = GitHubCollector()
        with patch.object(collector, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.side_effect = ValueError("Repository not found")
            with pytest.raises(ValueError, match="Repository not found"):
                await collector.get_commits("invalid", "repo")

    @pytest.mark.asyncio
    async def test_get_pull_requests_empty_response(self):
        collector = GitHubCollector()
        with patch.object(collector, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = []
            result = await collector.get_pull_requests("owner", "repo")
            assert result == []

    @pytest.mark.asyncio
    async def test_get_closed_issues_count(self):
        collector = GitHubCollector()
        mock_response = {"total_count": 150}
        with patch.object(collector, '_make_request', new_callable=AsyncMock) as mock_req:
            mock_req.return_value = mock_response
            result = await collector.get_closed_issues_count("owner", "repo")
            assert result == 150
