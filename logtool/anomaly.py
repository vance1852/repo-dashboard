from collections import defaultdict
from datetime import datetime, timedelta
from typing import List, Dict, Any

from .parsers import LogEntry


def mean(values: List[float]) -> float:
    if not values:
        return 0.0
    return sum(values) / len(values)


def stddev(values: List[float]) -> float:
    if len(values) < 2:
        return 0.0
    m = mean(values)
    variance = sum((x - m) ** 2 for x in values) / (len(values) - 1)
    return variance ** 0.5


class AnomalyDetector:
    def __init__(
        self,
        entries: List[LogEntry],
        threshold_qps: int = 1000,
        threshold_5xx_percent: float = 10.0,
        window_size: int = 10,
        stddev_multiplier: float = 3.0,
    ):
        self.entries = entries
        self.threshold_qps = threshold_qps
        self.threshold_5xx_percent = threshold_5xx_percent
        self.window_size = window_size
        self.stddev_multiplier = stddev_multiplier

    def detect_high_freq_ip(self) -> List[Dict[str, Any]]:
        alerts = []
        per_minute_ip_counts: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))

        for entry in self.entries:
            if entry.timestamp is None or entry.ip is None:
                continue
            minute_key = entry.timestamp.strftime("%Y-%m-%d %H:%M")
            per_minute_ip_counts[minute_key][entry.ip] += 1

        for minute, ip_counts in per_minute_ip_counts.items():
            for ip, count in ip_counts.items():
                if count >= self.threshold_qps:
                    alerts.append({
                        "type": "HIGH_FREQ_IP",
                        "time": minute,
                        "ip": ip,
                        "count": count,
                        "threshold": self.threshold_qps,
                        "message": f"IP {ip} 在 {minute} 有 {count} 次请求，超过阈值 {self.threshold_qps} 次/分钟",
                    })

        return alerts

    def detect_5xx_spike(self) -> List[Dict[str, Any]]:
        alerts = []
        per_minute_stats: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "5xx": 0})

        for entry in self.entries:
            if entry.timestamp is None:
                continue
            minute_key = entry.timestamp.strftime("%Y-%m-%d %H:%M")
            per_minute_stats[minute_key]["total"] += 1
            if entry.status is not None and 500 <= entry.status < 600:
                per_minute_stats[minute_key]["5xx"] += 1

        for minute, stats in per_minute_stats.items():
            if stats["total"] == 0:
                continue
            percent_5xx = (stats["5xx"] / stats["total"]) * 100
            if percent_5xx >= self.threshold_5xx_percent:
                alerts.append({
                    "type": "5XX_SPIKE",
                    "time": minute,
                    "total_requests": stats["total"],
                    "error_5xx_count": stats["5xx"],
                    "error_5xx_percent": round(percent_5xx, 2),
                    "threshold": self.threshold_5xx_percent,
                    "message": f"{minute} 5xx 错误占比 {round(percent_5xx, 2)}%，超过阈值 {self.threshold_5xx_percent}%",
                })

        return alerts

    def detect_response_time_spike(self) -> List[Dict[str, Any]]:
        alerts = []
        per_minute_rt: Dict[str, List[float]] = defaultdict(list)

        for entry in self.entries:
            if entry.timestamp is None or entry.response_time is None:
                continue
            minute_key = entry.timestamp.strftime("%Y-%m-%d %H:%M")
            per_minute_rt[minute_key].append(entry.response_time)

        sorted_minutes = sorted(per_minute_rt.keys())
        per_minute_avg = {}
        for minute in sorted_minutes:
            times = per_minute_rt[minute]
            if times:
                per_minute_avg[minute] = mean(times)

        window_values = []
        for minute in sorted_minutes:
            current_avg = per_minute_avg.get(minute)
            if current_avg is None:
                continue

            if len(window_values) >= self.window_size:
                window_mean = mean(window_values)
                window_std = stddev(window_values)
                threshold = window_mean + (self.stddev_multiplier * window_std)

                if window_std > 0 and current_avg > threshold:
                    alerts.append({
                        "type": "RESPONSE_TIME_SPIKE",
                        "time": minute,
                        "current_avg": round(current_avg, 4),
                        "window_mean": round(window_mean, 4),
                        "window_stddev": round(window_std, 4),
                        "threshold": round(threshold, 4),
                        "message": f"{minute} 平均响应时间 {round(current_avg, 4)}s 突增，超过阈值 {round(threshold, 4)}s",
                    })

            window_values.append(current_avg)
            if len(window_values) > self.window_size:
                window_values.pop(0)

        return alerts

    def detect_all(self) -> List[Dict[str, Any]]:
        alerts = []
        alerts.extend(self.detect_high_freq_ip())
        alerts.extend(self.detect_5xx_spike())
        alerts.extend(self.detect_response_time_spike())
        return alerts
