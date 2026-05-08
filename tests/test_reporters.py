import json
import os
import pytest
from logtool.models import LogEntry, AggregationResult, AnomalyAlert
from datetime import datetime, timezone, timedelta
from logtool.reporters.terminal_reporter import TerminalReporter
from logtool.reporters.json_reporter import JsonReporter
from logtool.reporters.html_reporter import HtmlReporter


def _make_result():
    tz = timezone(timedelta(hours=8))
    return AggregationResult(
        total_requests=1000,
        time_range_start=datetime(2024, 1, 8, 10, 0, 0, tzinfo=tz),
        time_range_end=datetime(2024, 1, 8, 11, 0, 0, tzinfo=tz),
        status_distribution={"2xx": 800, "3xx": 50, "4xx": 100, "5xx": 50},
        top_ips=[("192.168.1.1", 200), ("10.0.0.1", 150)],
        top_paths=[("/api/users", 300), ("/api/orders", 200)],
        response_time_percentiles={"P50": 0.05, "P90": 0.2, "P95": 0.5, "P99": 1.2},
        total_bytes=5000000,
        avg_response_size=5000.0,
        qps_by_minute={"2024-01-08 10:00": 120, "2024-01-08 10:01": 130},
        alerts=[
            AnomalyAlert(
                timestamp=datetime(2024, 1, 8, 10, 5, tzinfo=tz),
                anomaly_type="HIGH_FREQ_IP",
                detail="IP 10.0.0.1 made 1500 requests",
            )
        ],
    )


class TestTerminalReporter:
    def test_report_contains_sections(self):
        result = _make_result()
        reporter = TerminalReporter()
        output = reporter.report(result)
        assert "Overview" in output
        assert "HTTP Status Distribution" in output
        assert "Top 10 IPs" in output
        assert "Top 10 Paths" in output
        assert "Response Time Percentiles" in output
        assert "Traffic Statistics" in output
        assert "Anomaly Alerts" in output

    def test_empty_result(self):
        result = AggregationResult()
        reporter = TerminalReporter()
        output = reporter.report(result)
        assert "0" in output


class TestJsonReporter:
    def test_valid_json(self):
        result = _make_result()
        reporter = JsonReporter()
        output = reporter.report(result)
        data = json.loads(output)
        assert data["total_requests"] == 1000
        assert data["status_distribution"]["2xx"] == 800
        assert len(data["top_ips"]) == 2
        assert len(data["alerts"]) == 1

    def test_empty_result(self):
        result = AggregationResult()
        reporter = JsonReporter()
        output = reporter.report(result)
        data = json.loads(output)
        assert data["total_requests"] == 0


class TestHtmlReporter:
    def test_html_structure(self):
        result = _make_result()
        reporter = HtmlReporter()
        output = reporter.report(result)
        assert "<!DOCTYPE html>" in output
        assert "<html" in output
        assert "</html>" in output
        assert "LogSight" in output
        assert "Overview" in output
        assert "<table>" in output

    def test_empty_result(self):
        result = AggregationResult()
        reporter = HtmlReporter()
        output = reporter.report(result)
        assert "0" in output
