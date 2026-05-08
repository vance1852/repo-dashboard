from datetime import datetime, timedelta
import pytest

from logtool.parsers import LogEntry
from logtool.anomaly import AnomalyDetector, mean, stddev


def test_mean():
    assert mean([1, 2, 3, 4, 5]) == 3.0
    assert mean([]) == 0.0
    assert mean([10.5, 20.5]) == 15.5


def test_stddev():
    assert stddev([1, 1, 1, 1]) == 0.0
    assert stddev([1, 2, 3]) > 0


class TestAnomalyDetector:
    def test_detect_high_freq_ip(self):
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        entries = []
        for i in range(50):
            entries.append(LogEntry(
                timestamp=base_time,
                ip="192.168.1.100",
                status=200,
                path="/api/test",
            ))
        
        detector = AnomalyDetector(entries, threshold_qps=50)
        alerts = detector.detect_high_freq_ip()
        assert len(alerts) == 1
        assert alerts[0]["type"] == "HIGH_FREQ_IP"
        assert alerts[0]["ip"] == "192.168.1.100"

    def test_detect_5xx_spike(self):
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        entries = [
            LogEntry(timestamp=base_time, status=200),
            LogEntry(timestamp=base_time, status=200),
            LogEntry(timestamp=base_time, status=500),
            LogEntry(timestamp=base_time, status=500),
        ]
        
        detector = AnomalyDetector(entries, threshold_5xx_percent=40.0)
        alerts = detector.detect_5xx_spike()
        assert len(alerts) == 1
        assert alerts[0]["type"] == "5XX_SPIKE"

    def test_no_anomalies(self):
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        entries = [
            LogEntry(timestamp=base_time, ip="1.1.1.1", status=200),
            LogEntry(timestamp=base_time, ip="2.2.2.2", status=200),
        ]
        
        detector = AnomalyDetector(entries, threshold_qps=100, threshold_5xx_percent=50.0)
        alerts = detector.detect_all()
        assert len(alerts) == 0

    def test_detect_all(self):
        base_time = datetime(2024, 1, 1, 10, 0, 0)
        entries = []
        
        for i in range(10):
            entries.append(LogEntry(
                timestamp=base_time,
                ip="10.0.0.1",
                status=200,
                response_time=0.1,
            ))
        for i in range(5):
            entries.append(LogEntry(
                timestamp=base_time,
                ip="10.0.0.2",
                status=500,
                response_time=2.0,
            ))
        
        detector = AnomalyDetector(entries, threshold_qps=10, threshold_5xx_percent=30.0)
        alerts = detector.detect_all()
        assert len(alerts) >= 1
