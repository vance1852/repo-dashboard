from collections import Counter
from datetime import datetime
from typing import List, Optional
from logtool.models import LogEntry, AggregationResult


def _percentile(sorted_values: List[float], p: float) -> Optional[float]:
    if not sorted_values:
        return None
    n = len(sorted_values)
    k = (n - 1) * p / 100.0
    f = int(k)
    c = f + 1
    if c >= n:
        return sorted_values[f]
    d0 = sorted_values[f] * (c - k)
    d1 = sorted_values[c] * (k - f)
    return d0 + d1


def _minute_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M")


def _hour_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:00")


def aggregate(entries: List[LogEntry]) -> AggregationResult:
    result = AggregationResult()
    if not entries:
        return result

    result.total_requests = len(entries)

    timed = [e for e in entries if e.timestamp is not None]
    if timed:
        timed.sort(key=lambda e: e.timestamp)
        result.time_range_start = timed[0].timestamp
        result.time_range_end = timed[-1].timestamp

        qps_min = Counter()
        qps_hr = Counter()
        for e in timed:
            mk = _minute_key(e.timestamp)
            hk = _hour_key(e.timestamp)
            qps_min[mk] += 1
            qps_hr[hk] += 1
        result.qps_by_minute = dict(qps_min)
        result.qps_by_hour = dict(qps_hr)

    status_counter = Counter()
    for e in entries:
        code = e.status
        if 200 <= code < 300:
            status_counter["2xx"] += 1
        elif 300 <= code < 400:
            status_counter["3xx"] += 1
        elif 400 <= code < 500:
            status_counter["4xx"] += 1
        elif 500 <= code < 600:
            status_counter["5xx"] += 1
        else:
            status_counter["other"] += 1
    result.status_distribution = dict(status_counter)

    ip_counter = Counter(e.ip for e in entries if e.ip)
    result.top_ips = ip_counter.most_common(10)

    path_counter = Counter(e.path for e in entries if e.path)
    result.top_paths = path_counter.most_common(10)

    rt_values = sorted(e.response_time for e in entries if e.response_time is not None)
    if rt_values:
        result.response_time_percentiles = {
            "P50": _percentile(rt_values, 50),
            "P90": _percentile(rt_values, 90),
            "P95": _percentile(rt_values, 95),
            "P99": _percentile(rt_values, 99),
        }

    total_bytes = sum(e.size for e in entries)
    result.total_bytes = total_bytes
    entries_with_size = [e for e in entries if e.size > 0]
    if entries_with_size:
        result.avg_response_size = total_bytes / len(entries_with_size)

    return result
