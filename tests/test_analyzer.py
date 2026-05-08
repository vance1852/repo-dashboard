from datetime import datetime
import pytest

from logtool.parsers import LogEntry
from logtool.analyzer import Analyzer, percentile


def test_percentile():
    data = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert percentile(data, 0.5) == 3.0
    assert percentile(data, 0.0) == 1.0
    assert percentile(data, 1.0) == 5.0
    assert percentile([], 0.5) is None


class TestAnalyzer:
    @pytest.fixture
    def sample_entries(self):
        return [
            LogEntry(
                timestamp=datetime(2024, 1, 1, 10, 0, 0),
                ip="192.168.1.1",
                status=200,
                path="/api/users",
                method="GET",
                response_time=0.1,
                bytes=1024,
            ),
            LogEntry(
                timestamp=datetime(2024, 1, 1, 10, 0, 5),
                ip="192.168.1.2",
                status=200,
                path="/api/users",
                method="GET",
                response_time=0.2,
                bytes=1024,
            ),
            LogEntry(
                timestamp=datetime(2024, 1, 1, 10, 1, 0),
                ip="192.168.1.1",
                status=404,
                path="/api/orders",
                method="GET",
                response_time=0.3,
                bytes=128,
            ),
            LogEntry(
                timestamp=datetime(2024, 1, 1, 10, 1, 30),
                ip="192.168.1.3",
                status=500,
                path="/api/error",
                method="GET",
                response_time=1.5,
                bytes=512,
            ),
            LogEntry(
                timestamp=datetime(2024, 1, 1, 10, 2, 0),
                ip="192.168.1.1",
                status=200,
                path="/api/users",
                method="GET",
                response_time=0.15,
                bytes=1024,
            ),
        ]

    def test_total_requests(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        assert analyzer.get_total_requests() == 5

    def test_time_range(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        start, end = analyzer.get_time_range()
        assert start is not None
        assert end is not None
        assert start.hour == 10
        assert start.minute == 0
        assert end.minute == 2

    def test_status_distribution(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        dist = analyzer.get_status_distribution()
        assert dist["2xx"] == 3
        assert dist["4xx"] == 1
        assert dist["5xx"] == 1

    def test_top_ips(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        top_ips = analyzer.get_top_ips()
        assert top_ips[0][0] == "192.168.1.1"
        assert top_ips[0][1] == 3

    def test_top_paths(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        top_paths = analyzer.get_top_paths()
        assert top_paths[0][0] == "/api/users"
        assert top_paths[0][1] == 3

    def test_response_time_percentiles(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        percentiles = analyzer.get_response_time_percentiles()
        assert percentiles["P50"] is not None
        assert percentiles["P99"] is not None

    def test_traffic_stats(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        traffic = analyzer.get_traffic_stats()
        assert traffic["total_bytes"] == 1024 + 1024 + 128 + 512 + 1024

    def test_time_filter(self, sample_entries):
        start_time = datetime(2024, 1, 1, 10, 1, 0)
        end_time = datetime(2024, 1, 1, 10, 1, 30)
        analyzer = Analyzer(sample_entries, start=start_time, end=end_time)
        assert analyzer.get_total_requests() == 2

    def test_analyze(self, sample_entries):
        analyzer = Analyzer(sample_entries)
        result = analyzer.analyze()
        assert "total_requests" in result
        assert "time_range" in result
        assert "status_distribution" in result
        assert "top_ips" in result
        assert "top_paths" in result
        assert "response_time_percentiles" in result
        assert "traffic_stats" in result
