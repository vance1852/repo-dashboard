import os
import json
import pytest
from datetime import datetime, timezone, timedelta
from logtool.models import LogEntry
from logtool.aggregator import aggregate, _percentile
from logtool.anomaly import detect_all, detect_high_freq_ip, detect_5xx_surge, detect_response_time_surge


def _make_entry(
    ip="1.2.3.4",
    status=200,
    path="/",
    size=100,
    response_time=0.05,
    minute_offset=0,
):
    ts = datetime(2024, 1, 8, 10, 0, 0, tzinfo=timezone(timedelta(hours=8))) + timedelta(
        minutes=minute_offset
    )
    return LogEntry(
        timestamp=ts,
        ip=ip,
        method="GET",
        path=path,
        status=status,
        size=size,
        response_time=response_time,
    )


class TestPercentile:
    def test_p50(self):
        vals = [1, 2, 3, 4, 5]
        assert _percentile(vals, 50) == 3.0

    def test_p90(self):
        vals = list(range(1, 101))
        result = _percentile(vals, 90)
        assert 89 <= result <= 91

    def test_empty(self):
        assert _percentile([], 50) is None

    def test_single_value(self):
        assert _percentile([42.0], 99) == 42.0


class TestAggregate:
    def test_empty(self):
        result = aggregate([])
        assert result.total_requests == 0

    def test_basic_aggregation(self):
        entries = [
            _make_entry(ip="1.1.1.1", status=200, path="/a", size=100, minute_offset=0),
            _make_entry(ip="1.1.1.1", status=200, path="/a", size=200, minute_offset=1),
            _make_entry(ip="2.2.2.2", status=404, path="/b", size=50, minute_offset=2),
            _make_entry(ip="3.3.3.3", status=500, path="/c", size=0, minute_offset=3),
        ]
        result = aggregate(entries)
        assert result.total_requests == 4
        assert result.status_distribution["2xx"] == 2
        assert result.status_distribution["4xx"] == 1
        assert result.status_distribution["5xx"] == 1
        assert result.total_bytes == 350
        assert len(result.top_ips) == 3
        assert result.top_ips[0] == ("1.1.1.1", 2)

    def test_response_time_percentiles(self):
        entries = [
            _make_entry(response_time=float(i), minute_offset=i) for i in range(1, 101)
        ]
        result = aggregate(entries)
        assert "P50" in result.response_time_percentiles
        assert "P99" in result.response_time_percentiles
        p50 = result.response_time_percentiles["P50"]
        assert 48 <= p50 <= 52

    def test_time_range(self):
        entries = [_make_entry(minute_offset=i) for i in range(5)]
        result = aggregate(entries)
        assert result.time_range_start is not None
        assert result.time_range_end is not None
        assert result.time_range_end > result.time_range_start

    def test_qps_distribution(self):
        entries = [_make_entry(minute_offset=0) for _ in range(5)]
        entries += [_make_entry(minute_offset=1) for _ in range(3)]
        result = aggregate(entries)
        assert len(result.qps_by_minute) == 2


class TestAnomalyDetection:
    def test_high_freq_ip(self):
        entries = [_make_entry(ip="10.0.0.1", minute_offset=0) for _ in range(100)]
        entries += [_make_entry(ip="10.0.0.2", minute_offset=0) for _ in range(5)]
        alerts = detect_high_freq_ip(entries, threshold=50)
        assert len(alerts) >= 1
        assert alerts[0].anomaly_type == "HIGH_FREQ_IP"
        assert "10.0.0.1" in alerts[0].detail

    def test_no_high_freq_ip(self):
        entries = [_make_entry(ip=f"10.0.0.{i % 10}", minute_offset=i) for i in range(20)]
        alerts = detect_high_freq_ip(entries, threshold=50)
        assert len(alerts) == 0

    def test_5xx_surge(self):
        entries = [_make_entry(status=500, minute_offset=0) for _ in range(15)]
        entries += [_make_entry(status=200, minute_offset=0) for _ in range(5)]
        alerts = detect_5xx_surge(entries, threshold_pct=10.0)
        assert len(alerts) >= 1
        assert alerts[0].anomaly_type == "5XX_SURGE"

    def test_no_5xx_surge(self):
        entries = [_make_entry(status=200, minute_offset=0) for _ in range(20)]
        alerts = detect_5xx_surge(entries, threshold_pct=10.0)
        assert len(alerts) == 0

    def test_response_time_surge(self):
        entries = []
        for i in range(20):
            entries.append(_make_entry(response_time=0.05, minute_offset=i))
        for i in range(5):
            entries.append(_make_entry(response_time=5.0, minute_offset=20 + i))
        alerts = detect_response_time_surge(entries, window_size=5, sigma_mult=3.0)
        assert len(alerts) >= 1
        assert alerts[0].anomaly_type == "RESPONSE_TIME_SURGE"

    def test_detect_all(self):
        entries = [_make_entry(ip="10.0.0.1", status=500, minute_offset=0) for _ in range(100)]
        alerts = detect_all(entries, ip_threshold=50, surge_pct=10.0)
        high_freq = [a for a in alerts if a.anomaly_type == "HIGH_FREQ_IP"]
        surge = [a for a in alerts if a.anomaly_type == "5XX_SURGE"]
        assert len(high_freq) >= 1
        assert len(surge) >= 1
