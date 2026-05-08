from collections import defaultdict
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple

from .parsers import LogEntry


def percentile(data: List[float], p: float) -> Optional[float]:
    if not data:
        return None
    sorted_data = sorted(data)
    n = len(sorted_data)
    index = int(p * (n - 1))
    return sorted_data[index]


def _to_naive(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=None)


class Analyzer:
    def __init__(self, entries: List[LogEntry], start: Optional[datetime] = None, end: Optional[datetime] = None):
        self.entries = self._filter_by_time(entries, start, end)

    def _filter_by_time(self, entries: List[LogEntry], start: Optional[datetime], end: Optional[datetime]) -> List[LogEntry]:
        if start is None and end is None:
            return entries
        start_naive = _to_naive(start)
        end_naive = _to_naive(end)
        filtered = []
        for entry in entries:
            if entry.timestamp is None:
                continue
            ts_naive = _to_naive(entry.timestamp)
            if start_naive and ts_naive < start_naive:
                continue
            if end_naive and ts_naive > end_naive:
                continue
            filtered.append(entry)
        return filtered

    def get_total_requests(self) -> int:
        return len(self.entries)

    def get_time_range(self) -> Tuple[Optional[datetime], Optional[datetime]]:
        timestamps = [e.timestamp for e in self.entries if e.timestamp is not None]
        if not timestamps:
            return (None, None)
        return (min(timestamps), max(timestamps))

    def get_qps_distribution(self, by_minute: bool = True) -> Dict[str, int]:
        distribution = defaultdict(int)
        for entry in self.entries:
            if entry.timestamp is None:
                continue
            if by_minute:
                key = entry.timestamp.strftime("%Y-%m-%d %H:%M")
            else:
                key = entry.timestamp.strftime("%Y-%m-%d %H")
            distribution[key] += 1
        return dict(sorted(distribution.items()))

    def get_status_distribution(self) -> Dict[str, int]:
        distribution = {"2xx": 0, "3xx": 0, "4xx": 0, "5xx": 0, "other": 0}
        for entry in self.entries:
            if entry.status is None:
                distribution["other"] += 1
                continue
            status = entry.status
            if 200 <= status < 300:
                distribution["2xx"] += 1
            elif 300 <= status < 400:
                distribution["3xx"] += 1
            elif 400 <= status < 500:
                distribution["4xx"] += 1
            elif 500 <= status < 600:
                distribution["5xx"] += 1
            else:
                distribution["other"] += 1
        return distribution

    def get_status_detail(self) -> Dict[int, int]:
        distribution = defaultdict(int)
        for entry in self.entries:
            if entry.status is not None:
                distribution[entry.status] += 1
        return dict(sorted(distribution.items()))

    def get_top_ips(self, top_n: int = 10) -> List[Tuple[str, int]]:
        ip_counts = defaultdict(int)
        for entry in self.entries:
            if entry.ip:
                ip_counts[entry.ip] += 1
        sorted_ips = sorted(ip_counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_ips[:top_n]

    def get_top_paths(self, top_n: int = 10) -> List[Tuple[str, int]]:
        path_counts = defaultdict(int)
        for entry in self.entries:
            if entry.path:
                path_counts[entry.path] += 1
        sorted_paths = sorted(path_counts.items(), key=lambda x: x[1], reverse=True)
        return sorted_paths[:top_n]

    def get_response_time_percentiles(self) -> Dict[str, Optional[float]]:
        times = [e.response_time for e in self.entries if e.response_time is not None]
        if not times:
            return {"P50": None, "P90": None, "P95": None, "P99": None}
        return {
            "P50": percentile(times, 0.5),
            "P90": percentile(times, 0.9),
            "P95": percentile(times, 0.95),
            "P99": percentile(times, 0.99),
        }

    def get_response_time_stats(self) -> Dict[str, Optional[float]]:
        times = [e.response_time for e in self.entries if e.response_time is not None]
        if not times:
            return {"min": None, "max": None, "avg": None, "count": 0}
        return {
            "min": min(times),
            "max": max(times),
            "avg": sum(times) / len(times),
            "count": len(times),
        }

    def get_traffic_stats(self) -> Dict[str, Optional[float]]:
        bytes_list = [e.bytes for e in self.entries if e.bytes is not None and e.bytes > 0]
        if not bytes_list:
            return {"total_bytes": 0, "avg_bytes": None, "count": 0}
        total = sum(bytes_list)
        return {
            "total_bytes": total,
            "avg_bytes": total / len(bytes_list),
            "count": len(bytes_list),
        }

    def analyze(self) -> Dict:
        start_time, end_time = self.get_time_range()
        return {
            "total_requests": self.get_total_requests(),
            "time_range": {
                "start": start_time,
                "end": end_time,
            },
            "qps_by_minute": self.get_qps_distribution(by_minute=True),
            "qps_by_hour": self.get_qps_distribution(by_minute=False),
            "status_distribution": self.get_status_distribution(),
            "status_detail": self.get_status_detail(),
            "top_ips": self.get_top_ips(),
            "top_paths": self.get_top_paths(),
            "response_time_percentiles": self.get_response_time_percentiles(),
            "response_time_stats": self.get_response_time_stats(),
            "traffic_stats": self.get_traffic_stats(),
        }
