"""
Aggregator 模块单元测试
"""
import pytest
from datetime import datetime, timedelta

from app.aggregator import (
    aggregate_commits_by_week,
    aggregate_issues_status,
    calculate_pr_merge_time,
    aggregate_pr_merge_times,
    calculate_average_merge_time,
    get_pr_merge_summary,
    process_repository_data
)


class TestAggregateCommitsByWeek:
    """按周聚合 commit 测试类"""
    
    def test_normal_case(self):
        """测试正常路径 - 多个日期的 commits"""
        commits = [
            {"sha": "1", "date": "2024-01-15T10:00:00Z"},  # 周一
            {"sha": "2", "date": "2024-01-16T10:00:00Z"},  # 周二
            {"sha": "3", "date": "2024-01-22T10:00:00Z"},  # 下周一
        ]
        
        result = aggregate_commits_by_week(commits)
        
        assert len(result) == 2
        assert result[0]["week_start"] == "2024-01-15"
        assert result[0]["count"] == 2
        assert result[1]["week_start"] == "2024-01-22"
        assert result[1]["count"] == 1
    
    def test_empty_commits(self):
        """测试空 commits 列表"""
        result = aggregate_commits_by_week([])
        
        assert result == []
    
    def test_missing_date(self):
        """测试缺失日期字段"""
        commits = [
            {"sha": "1", "date": "2024-01-15T10:00:00Z"},
            {"sha": "2"},  # 缺少 date
            {"sha": "3", "date": ""},  # 空 date
        ]
        
        result = aggregate_commits_by_week(commits)
        
        assert len(result) == 1
        assert result[0]["count"] == 1
    
    def test_invalid_date_format(self):
        """测试无效日期格式"""
        commits = [
            {"sha": "1", "date": "2024-01-15T10:00:00Z"},
            {"sha": "2", "date": "invalid-date"},
        ]
        
        result = aggregate_commits_by_week(commits)
        
        assert len(result) == 1
        assert result[0]["count"] == 1
    
    def test_same_week_commits(self):
        """测试同一周的多个 commits"""
        commits = [
            {"sha": "1", "date": "2024-01-15T10:00:00Z"},  # 周一
            {"sha": "2", "date": "2024-01-17T10:00:00Z"},  # 周三
            {"sha": "3", "date": "2024-01-19T10:00:00Z"},  # 周五
        ]
        
        result = aggregate_commits_by_week(commits)
        
        assert len(result) == 1
        assert result[0]["count"] == 3


class TestAggregateIssuesStatus:
    """Issues 状态聚合测试类"""
    
    def test_normal_case(self):
        """测试正常路径"""
        issues_data = {"open_count": 10, "closed_count": 20}
        
        result = aggregate_issues_status(issues_data)
        
        assert result["open"] == 10
        assert result["closed"] == 20
        assert result["total"] == 30
        assert result["open_percentage"] == 33.33
        assert result["closed_percentage"] == 66.67
    
    def test_zero_issues(self):
        """测试零 issues"""
        issues_data = {"open_count": 0, "closed_count": 0}
        
        result = aggregate_issues_status(issues_data)
        
        assert result["open"] == 0
        assert result["closed"] == 0
        assert result["total"] == 0
        assert result["open_percentage"] == 0
        assert result["closed_percentage"] == 0
    
    def test_only_open_issues(self):
        """测试只有 open issues"""
        issues_data = {"open_count": 5, "closed_count": 0}
        
        result = aggregate_issues_status(issues_data)
        
        assert result["open"] == 5
        assert result["closed"] == 0
        assert result["total"] == 5
        assert result["open_percentage"] == 100.0
        assert result["closed_percentage"] == 0.0
    
    def test_only_closed_issues(self):
        """测试只有 closed issues"""
        issues_data = {"open_count": 0, "closed_count": 15}
        
        result = aggregate_issues_status(issues_data)
        
        assert result["open"] == 0
        assert result["closed"] == 15
        assert result["total"] == 15
        assert result["open_percentage"] == 0.0
        assert result["closed_percentage"] == 100.0
    
    def test_missing_keys(self):
        """测试缺失键值"""
        issues_data = {}
        
        result = aggregate_issues_status(issues_data)
        
        assert result["open"] == 0
        assert result["closed"] == 0
        assert result["total"] == 0


class TestCalculatePRMergeTime:
    """PR 合并耗时计算测试类"""
    
    def test_normal_merge(self):
        """测试正常合并"""
        pr = {
            "number": 1,
            "created_at": "2024-01-15T10:00:00Z",
            "merged_at": "2024-01-16T10:00:00Z"
        }
        
        result = calculate_pr_merge_time(pr)
        
        assert result == 24.0  # 24 小时
    
    def test_partial_day_merge(self):
        """测试部分天数合并"""
        pr = {
            "number": 1,
            "created_at": "2024-01-15T10:00:00Z",
            "merged_at": "2024-01-15T16:00:00Z"
        }
        
        result = calculate_pr_merge_time(pr)
        
        assert result == 6.0  # 6 小时
    
    def test_not_merged(self):
        """测试未合并的 PR"""
        pr = {
            "number": 1,
            "created_at": "2024-01-15T10:00:00Z",
            "merged_at": None
        }
        
        result = calculate_pr_merge_time(pr)
        
        assert result is None
    
    def test_missing_created_at(self):
        """测试缺少 created_at"""
        pr = {
            "number": 1,
            "merged_at": "2024-01-16T10:00:00Z"
        }
        
        result = calculate_pr_merge_time(pr)
        
        assert result is None
    
    def test_invalid_date_format(self):
        """测试无效日期格式"""
        pr = {
            "number": 1,
            "created_at": "invalid",
            "merged_at": "also-invalid"
        }
        
        result = calculate_pr_merge_time(pr)
        
        assert result is None


class TestAggregatePRMergeTimes:
    """PR 合并耗时聚合测试类"""
    
    def test_normal_case(self):
        """测试正常路径"""
        prs = [
            {
                "number": 1,
                "title": "PR 1",
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"
            },
            {
                "number": 2,
                "title": "PR 2",
                "created_at": "2024-01-17T10:00:00Z",
                "merged_at": "2024-01-18T10:00:00Z"
            }
        ]
        
        result = aggregate_pr_merge_times(prs)
        
        assert len(result) == 2
        assert result[0]["pr_number"] == 1
        assert result[0]["merge_time_hours"] == 24.0
        assert result[1]["pr_number"] == 2
        assert result[1]["merge_time_hours"] == 24.0
    
    def test_empty_prs(self):
        """测试空 PR 列表"""
        result = aggregate_pr_merge_times([])
        
        assert result == []
    
    def test_mixed_merged_unmerged(self):
        """测试混合合并和未合并"""
        prs = [
            {
                "number": 1,
                "title": "Merged PR",
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"
            },
            {
                "number": 2,
                "title": "Unmerged PR",
                "created_at": "2024-01-17T10:00:00Z",
                "merged_at": None
            }
        ]
        
        result = aggregate_pr_merge_times(prs)
        
        assert len(result) == 2
        assert result[0]["merge_time_hours"] == 24.0
        assert result[1]["merge_time_hours"] is None


class TestCalculateAverageMergeTime:
    """平均合并耗时计算测试类"""
    
    def test_normal_case(self):
        """测试正常路径"""
        prs = [
            {
                "number": 1,
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"  # 24 小时
            },
            {
                "number": 2,
                "created_at": "2024-01-17T10:00:00Z",
                "merged_at": "2024-01-18T10:00:00Z"  # 24 小时
            }
        ]
        
        result = calculate_average_merge_time(prs)
        
        assert result == 24.0
    
    def test_no_merged_prs(self):
        """测试没有已合并的 PR"""
        prs = [
            {
                "number": 1,
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": None
            }
        ]
        
        result = calculate_average_merge_time(prs)
        
        assert result is None
    
    def test_empty_prs(self):
        """测试空 PR 列表"""
        result = calculate_average_merge_time([])
        
        assert result is None
    
    def test_various_merge_times(self):
        """测试不同合并时间"""
        prs = [
            {
                "number": 1,
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"  # 24 小时
            },
            {
                "number": 2,
                "created_at": "2024-01-17T10:00:00Z",
                "merged_at": "2024-01-17T22:00:00Z"  # 12 小时
            }
        ]
        
        result = calculate_average_merge_time(prs)
        
        assert result == 18.0  # (24 + 12) / 2


class TestGetPRMergeSummary:
    """PR 合并摘要测试类"""
    
    def test_normal_case(self):
        """测试正常路径"""
        prs = [
            {
                "number": 1,
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"
            },
            {
                "number": 2,
                "created_at": "2024-01-17T10:00:00Z",
                "merged_at": "2024-01-18T10:00:00Z"
            }
        ]
        
        result = get_pr_merge_summary(prs)
        
        assert result["total_prs"] == 2
        assert result["merged_prs"] == 2
        assert result["unmerged_prs"] == 0
        assert result["average_merge_time_hours"] == 24.0
        assert len(result["prs_detail"]) == 2
    
    def test_mixed_prs(self):
        """测试混合状态"""
        prs = [
            {
                "number": 1,
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"
            },
            {
                "number": 2,
                "created_at": "2024-01-17T10:00:00Z",
                "merged_at": None
            }
        ]
        
        result = get_pr_merge_summary(prs)
        
        assert result["total_prs"] == 2
        assert result["merged_prs"] == 1
        assert result["unmerged_prs"] == 1
        assert result["average_merge_time_hours"] == 24.0


class TestProcessRepositoryData:
    """完整数据处理测试类"""
    
    def test_full_integration(self):
        """测试完整数据流"""
        commits = [
            {"sha": "1", "date": "2024-01-15T10:00:00Z"},
            {"sha": "2", "date": "2024-01-16T10:00:00Z"}
        ]
        issues_data = {"open_count": 5, "closed_count": 10}
        pull_requests = [
            {
                "number": 1,
                "title": "Test PR",
                "created_at": "2024-01-15T10:00:00Z",
                "merged_at": "2024-01-16T10:00:00Z"
            }
        ]
        
        result = process_repository_data(commits, issues_data, pull_requests)
        
        assert result["commits"]["total"] == 2
        assert result["commits"]["by_week"][0]["count"] == 2
        assert result["issues"]["open"] == 5
        assert result["issues"]["closed"] == 10
        assert result["pull_requests"]["summary"]["total_prs"] == 1
        assert result["pull_requests"]["detail"][0]["merge_time_hours"] == 24.0
    
    def test_empty_data(self):
        """测试空数据"""
        result = process_repository_data([], {"open_count": 0, "closed_count": 0}, [])
        
        assert result["commits"]["total"] == 0
        assert result["commits"]["by_week"] == []
        assert result["issues"]["total"] == 0
        assert result["pull_requests"]["summary"]["total_prs"] == 0
