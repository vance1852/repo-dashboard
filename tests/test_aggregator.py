import pytest
from datetime import datetime, timezone, timedelta

from backend.aggregator import Aggregator


class TestAggregator:
    @pytest.fixture
    def aggregator(self):
        return Aggregator()

    def test_aggregate_commits_by_week_normal(self, aggregator):
        now = datetime.now(timezone.utc)
        commits = [
            {"commit": {"author": {"date": (now - timedelta(days=2)).isoformat()}}},
            {"commit": {"author": {"date": (now - timedelta(days=5)).isoformat()}}},
            {"commit": {"author": {"date": (now - timedelta(days=8)).isoformat()}}},
            {"commit": {"author": {"date": (now - timedelta(days=15)).isoformat()}}},
            {"commit": {"author": {"date": (now - timedelta(days=22)).isoformat()}}},
        ]
        
        result = aggregator.aggregate_commits_by_week(commits)
        
        assert result["week_1"] == 2
        assert result["week_2"] == 1
        assert result["week_3"] == 1
        assert result["week_4"] == 1

    def test_aggregate_commits_by_week_empty_data(self, aggregator):
        commits = []
        
        result = aggregator.aggregate_commits_by_week(commits)
        
        assert result == {"week_1": 0, "week_2": 0, "week_3": 0, "week_4": 0}

    def test_aggregate_commits_by_week_invalid_dates(self, aggregator):
        commits = [
            {"commit": {"author": {}}},
            {"commit": {"author": {"date": "invalid date"}}},
            {},
        ]
        
        result = aggregator.aggregate_commits_by_week(commits)
        
        assert result == {"week_1": 0, "week_2": 0, "week_3": 0, "week_4": 0}

    def test_aggregate_issues_ratio_normal(self, aggregator):
        issues_count = {"open": 25, "closed": 75}
        
        result = aggregator.aggregate_issues_ratio(issues_count)
        
        assert result["open"] == 25
        assert result["closed"] == 75

    def test_aggregate_issues_ratio_empty_data(self, aggregator):
        issues_count = {}
        
        result = aggregator.aggregate_issues_ratio(issues_count)
        
        assert result == {"open": 0, "closed": 0}

    def test_aggregate_issues_ratio_missing_keys(self, aggregator):
        issues_count = {"open": 10}
        
        result = aggregator.aggregate_issues_ratio(issues_count)
        
        assert result["open"] == 10
        assert result["closed"] == 0

    def test_aggregate_pr_merge_times_normal(self, aggregator):
        prs = [
            {
                "created_at": "2024-01-14T10:30:00Z",
                "merged_at": "2024-01-15T14:30:00Z"
            },
            {
                "created_at": "2024-01-10T08:00:00Z",
                "merged_at": "2024-01-10T12:30:00Z"
            }
        ]
        
        result = aggregator.aggregate_pr_merge_times(prs)
        
        assert len(result) == 10
        assert result[0]["merge_hours"] == 28.0
        assert result[1]["merge_hours"] == 4.5

    def test_aggregate_pr_merge_times_empty_data(self, aggregator):
        prs = []
        
        result = aggregator.aggregate_pr_merge_times(prs)
        
        assert len(result) == 10
        assert all(r["merge_hours"] == 0 for r in result)

    def test_aggregate_pr_merge_times_missing_dates(self, aggregator):
        prs = [
            {"created_at": None, "merged_at": "2024-01-15T14:30:00Z"},
            {"created_at": "2024-01-14T10:30:00Z", "merged_at": None},
            {"created_at": "invalid", "merged_at": "2024-01-15T14:30:00Z"},
        ]
        
        result = aggregator.aggregate_pr_merge_times(prs)
        
        assert result[0]["merge_hours"] == 0
        assert result[1]["merge_hours"] == 0
        assert result[2]["merge_hours"] == 0
