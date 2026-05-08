from logtool.models import AggregationResult
from logtool.reporters.base import BaseReporter


class HtmlReporter(BaseReporter):
    def report(self, result: AggregationResult) -> str:
        rows = []
        rows.append("<!DOCTYPE html>")
        rows.append("<html lang='en'><head><meta charset='UTF-8'>")
        rows.append("<title>LogSight Analysis Report</title>")
        rows.append("<style>")
        rows.append("body{font-family:Arial,sans-serif;margin:40px;background:#f5f5f5;color:#333}")
        rows.append("h1{color:#2c3e50;border-bottom:2px solid #3498db;padding-bottom:10px}")
        rows.append("h2{color:#2c3e50;margin-top:30px}")
        rows.append("table{border-collapse:collapse;width:100%;margin:10px 0;background:#fff}")
        rows.append("th,td{border:1px solid #ddd;padding:8px 12px;text-align:left}")
        rows.append("th{background:#3498db;color:#fff}")
        rows.append("tr:nth-child(even){background:#f9f9f9}")
        rows.append(".alert{background:#ffe0e0;border-left:4px solid #e74c3c;padding:10px;margin:5px 0}")
        rows.append(".alert-type{font-weight:bold;color:#e74c3c}")
        rows.append(".metric{display:inline-block;width:200px;font-weight:bold}")
        rows.append(".ok{color:#27ae60}.warn{color:#e67e22}.err{color:#e74c3c}")
        rows.append("</style></head><body>")
        rows.append("<h1>LogSight Analysis Report</h1>")

        rows.append("<h2>Overview</h2>")
        rows.append(f"<p><span class='metric'>Total Requests:</span> {result.total_requests}</p>")
        if result.time_range_start and result.time_range_end:
            rows.append(f"<p><span class='metric'>Time Range:</span> {result.time_range_start} ~ {result.time_range_end}</p>")
        duration_sec = None
        if result.time_range_start and result.time_range_end:
            duration_sec = (result.time_range_end - result.time_range_start).total_seconds()
            if duration_sec > 0:
                avg_qps = result.total_requests / duration_sec
                rows.append(f"<p><span class='metric'>Average QPS:</span> {avg_qps:.2f}</p>")

        rows.append("<h2>HTTP Status Distribution</h2>")
        rows.append("<table><tr><th>Category</th><th>Count</th><th>Percentage</th></tr>")
        for cat in ("2xx", "3xx", "4xx", "5xx", "other"):
            count = result.status_distribution.get(cat, 0)
            pct = (count / result.total_requests * 100) if result.total_requests else 0
            cls = "err" if cat == "5xx" else ("warn" if cat == "4xx" else "ok")
            rows.append(f"<tr><td>{cat}</td><td class='{cls}'>{count}</td><td>{pct:.1f}%</td></tr>")
        rows.append("</table>")

        rows.append("<h2>Top 10 IPs</h2>")
        rows.append("<table><tr><th>#</th><th>IP</th><th>Count</th></tr>")
        for i, (ip, count) in enumerate(result.top_ips, 1):
            rows.append(f"<tr><td>{i}</td><td>{ip}</td><td>{count}</td></tr>")
        rows.append("</table>")

        rows.append("<h2>Top 10 Paths</h2>")
        rows.append("<table><tr><th>#</th><th>Path</th><th>Count</th></tr>")
        for i, (path, count) in enumerate(result.top_paths, 1):
            rows.append(f"<tr><td>{i}</td><td>{path}</td><td>{count}</td></tr>")
        rows.append("</table>")

        if result.response_time_percentiles:
            rows.append("<h2>Response Time Percentiles</h2>")
            rows.append("<table><tr><th>Percentile</th><th>Time (ms)</th></tr>")
            for p_name in ("P50", "P90", "P95", "P99"):
                val = result.response_time_percentiles.get(p_name)
                if val is not None:
                    rows.append(f"<tr><td>{p_name}</td><td>{val:.2f}</td></tr>")
            rows.append("</table>")

        rows.append("<h2>Traffic Statistics</h2>")
        rows.append(f"<p><span class='metric'>Total Bytes:</span> {result.total_bytes:,}</p>")
        rows.append(f"<p><span class='metric'>Avg Response Size:</span> {result.avg_response_size:,.0f} bytes</p>")

        if result.qps_by_minute:
            rows.append("<h2>QPS by Minute</h2>")
            rows.append("<table><tr><th>Minute</th><th>Requests</th><th>QPS</th></tr>")
            sorted_min = sorted(result.qps_by_minute.items())
            for minute, count in sorted_min[:30]:
                qps = count / 60.0
                rows.append(f"<tr><td>{minute}</td><td>{count}</td><td>{qps:.2f}</td></tr>")
            if len(sorted_min) > 30:
                rows.append(f"<tr><td colspan='3'>... {len(sorted_min) - 30} more minutes</td></tr>")
            rows.append("</table>")

        if result.alerts:
            rows.append("<h2>Anomaly Alerts</h2>")
            for alert in result.alerts:
                ts_str = str(alert.timestamp) if alert.timestamp else "N/A"
                rows.append(f"<div class='alert'><span class='alert-type'>[{alert.anomaly_type}]</span> {ts_str}<br/>{alert.detail}</div>")
        else:
            rows.append("<h2>Anomaly Alerts</h2><p class='ok'>No anomalies detected.</p>")

        rows.append("</body></html>")
        return "\n".join(rows)
