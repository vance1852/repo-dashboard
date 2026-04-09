import pytest
from unittest.mock import AsyncMock
from backend.aggregator import DataAggregator


class TestDataAggregator:
    @pytest.fixture
    def mock_collector(self):
        collector = AsyncMock()
        return collector

    @pytest.fixture
    def aggregator(self, mock_collector):
        return DataAggregator(mock_collector)

    @pytest.mark.asyncio
    async def test_commit_frequency_aggregation(self, aggregator, mock_collector):
        mock_collector.get_commits.return_value = [
            {"commit": {"author": {"date": "2024-01-15T10:00:00Z"}}},
            {"commit": {"author": {"date": "2024-01-16T11:00:00Z"}}},
            {"commit": {"author": {"date": "2024-01-23T10:00:00Z"}}}
        ]
        result = await aggregator.get_commit_frequency("owner", "repo")
        assert "weeks" in result
        assert "commits" in result
        assert sum(result["commits"]) == 3

    @pytest.mark.asyncio
    async def test_empty_commits_data(self, aggregator, mock_collector):
        mock_collector.get_commits.return_value = []
        result = await aggregator.get_commit_frequency("owner", "repo")
        assert result["weeks"] == []
        assert result["commits"] == []

    @pytest.mark.asyncio
    async def test_issue_counts(self, aggregator, mock_collector):
        mock_collector.get_issues.return_value = {"open": 25}
        mock_collector.get_closed_issues_count.return_value = 120
        result = await aggregator.get_issue_counts("owner", "repo")
        assert result["open"] == 25
        assert result["closed"] == 120

    @pytest.mark.asyncio
    async def test_pr_merge_times_with_unmerged_prs(self, aggregator, mock_collector):
        mock_collector.get_pull_requests.return_value = [
            {"number": 1, "created_at": "2024-01-15T10:00:00Z", "merged_at": "2024-01-15T12:00:00Z"},
            {"number": 2, "created_at": "2024-01-16T10:00:00Z", "merged_at": None},
            {"number": 3, "created_at": "2024-01-17T08:00:00Z", "merged_at": "2024-01-17T16:00:00Z"}
        ]
        result = await aggregator.get_pr_merge_times("owner", "repo")
        assert len(result["merge_times"]) == 2
        assert len(result["pr_numbers"]) == 2
        assert result["pr_numbers"] == ["1", "3"]
        assert result["average"] > 0

    @pytest.mark.asyncio
    async def test_pr_merge_times_empty_data(self, aggregator, mock_collector):
        mock_collector.get_pull_requests.return_value = []
        result = await aggregator.get_pr_merge_times("owner", "repo")
        assert result["merge_times"] == []
        assert result["pr_numbers"] == []
        assert result["average"] == 0
