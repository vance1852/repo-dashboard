import math
from collections import Counter, defaultdict
from datetime import datetime
from typing import List
from logtool.models import LogEntry, AnomalyAlert


def _minute_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d %H:%M")


def detect_high_freq_ip(
    entries: List[LogEntry], threshold: int = 1000
) -> List[AnomalyAlert]:
    alerts = []
    minute_ip = defaultdict(Counter)
    for e in entries:
        if e.timestamp and e.ip:
            mk = _minute_key(e.timestamp)
            minute_ip[mk][e.ip] += 1

    for minute, ip_counts in minute_ip.items():
        for ip, count in ip_counts.items():
            if count >= threshold:
                alerts.append(
                    AnomalyAlert(
                        timestamp=datetime.strptime(minute, "%Y-%m-%d %H:%M"),
                        anomaly_type="HIGH_FREQ_IP",
                        detail=f"IP {ip} made {count} requests in minute {minute} (threshold={threshold})",
                    )
                )
    return alerts


def detect_5xx_surge(
    entries: List[LogEntry], threshold_pct: float = 10.0
) -> List[AnomalyAlert]:
    alerts = []
    minute_total = Counter()
    minute_5xx = Counter()
    for e in entries:
        if e.timestamp:
            mk = _minute_key(e.timestamp)
            minute_total[mk] += 1
            if 500 <= e.status < 600:
                minute_5xx[mk] += 1

    for minute, total in minute_total.items():
        count_5xx = minute_5xx.get(minute, 0)
        if total > 0:
            pct = (count_5xx / total) * 100
            if pct > threshold_pct:
                alerts.append(
                    AnomalyAlert(
                        timestamp=datetime.strptime(minute, "%Y-%m-%d %H:%M"),
                        anomaly_type="5XX_SURGE",
                        detail=f"5xx errors {count_5xx}/{total} ({pct:.1f}%) in minute {minute} (threshold={threshold_pct}%)",
                    )
                )
    return alerts


def detect_response_time_surge(
    entries: List[LogEntry], window_size: int = 5, sigma_mult: float = 3.0
) -> List[AnomalyAlert]:
    alerts = []
    timed = [
        (e.timestamp, e.response_time)
        for e in entries
        if e.timestamp is not None and e.response_time is not None
    ]
    timed.sort(key=lambda x: x[0])
    if len(timed) < window_size + 1:
        return alerts

    minute_rts = defaultdict(list)
    for ts, rt in timed:
        mk = _minute_key(ts)
        minute_rts[mk].append(rt)

    minutes = sorted(minute_rts.keys())
    minute_avgs = []
    for m in minutes:
        rts = minute_rts[m]
        avg = sum(rts) / len(rts)
        minute_avgs.append((m, avg))

    if len(minute_avgs) < window_size + 1:
        return alerts

    for i in range(window_size, len(minute_avgs)):
        window = [minute_avgs[j][1] for j in range(i - window_size, i)]
        w_mean = sum(window) / len(window)
        w_var = sum((x - w_mean) ** 2 for x in window) / len(window)
        w_std = math.sqrt(w_var)
        current = minute_avgs[i][1]
        if w_std > 0 and current > w_mean + sigma_mult * w_std:
            alerts.append(
                AnomalyAlert(
                    timestamp=datetime.strptime(
                        minute_avgs[i][0], "%Y-%m-%d %H:%M"
                    ),
                    anomaly_type="RESPONSE_TIME_SURGE",
                    detail=f"Avg response time {current:.2f}ms in minute {minute_avgs[i][0]}, "
                    f"window mean={w_mean:.2f}ms, std={w_std:.2f}ms, threshold={w_mean + sigma_mult * w_std:.2f}ms",
                )
            )
        elif w_std == 0 and current > w_mean * 3:
            alerts.append(
                AnomalyAlert(
                    timestamp=datetime.strptime(
                        minute_avgs[i][0], "%Y-%m-%d %H:%M"
                    ),
                    anomaly_type="RESPONSE_TIME_SURGE",
                    detail=f"Avg response time {current:.2f}ms in minute {minute_avgs[i][0]}, "
                    f"window mean={w_mean:.2f}ms (zero variance), current is >3x window mean",
                )
            )
    return alerts


def detect_all(
    entries: List[LogEntry],
    ip_threshold: int = 1000,
    surge_pct: float = 10.0,
    rt_window: int = 5,
    rt_sigma: float = 3.0,
) -> List[AnomalyAlert]:
    alerts = []
    alerts.extend(detect_high_freq_ip(entries, ip_threshold))
    alerts.extend(detect_5xx_surge(entries, surge_pct))
    alerts.extend(detect_response_time_surge(entries, rt_window, rt_sigma))
    alerts.sort(key=lambda a: a.timestamp or datetime.min)
    return alerts
