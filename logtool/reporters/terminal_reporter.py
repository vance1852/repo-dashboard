from logtool.models import AggregationResult
from logtool.reporters.base import BaseReporter


class TerminalReporter(BaseReporter):
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"
    BOLD = "\033[1m"
    RESET = "\033[0m"

    def report(self, result: AggregationResult) -> str:
        lines = []
        B = self.BOLD
        R = self.RESET
        G = self.GREEN
        C = self.CYAN
        Y = self.YELLOW
        RD = self.RED

        lines.append(f"\n{B}{'='*60}{R}")
        lines.append(f"{B}  LogSight Analysis Report{R}")
        lines.append(f"{B}{'='*60}{R}\n")

        lines.append(f"{B}Overview{R}")
        lines.append(f"  Total Requests:     {G}{result.total_requests}{R}")
        if result.time_range_start and result.time_range_end:
            lines.append(f"  Time Range:         {C}{result.time_range_start}{R} ~ {C}{result.time_range_end}{R}")

        duration_sec = None
        if result.time_range_start and result.time_range_end:
            duration_sec = (result.time_range_end - result.time_range_start).total_seconds()
            if duration_sec > 0:
                avg_qps = result.total_requests / duration_sec
                lines.append(f"  Average QPS:        {G}{avg_qps:.2f}{R}")

        lines.append(f"\n{B}HTTP Status Distribution{R}")
        for cat in ("2xx", "3xx", "4xx", "5xx", "other"):
            count = result.status_distribution.get(cat, 0)
            pct = (count / result.total_requests * 100) if result.total_requests else 0
            color = RD if cat == "5xx" else (Y if cat == "4xx" else G)
            lines.append(f"  {cat:>6}: {color}{count:<8}{R} ({pct:.1f}%)")

        lines.append(f"\n{B}Top 10 IPs{R}")
        lines.append(f"  {'IP':<20} {'Count':>8}")
        lines.append(f"  {'-'*20} {'-'*8}")
        for ip, count in result.top_ips:
            lines.append(f"  {C}{ip:<20}{R} {count:>8}")

        lines.append(f"\n{B}Top 10 Paths{R}")
        lines.append(f"  {'Path':<50} {'Count':>8}")
        lines.append(f"  {'-'*50} {'-'*8}")
        for path, count in result.top_paths:
            display_path = path[:48] + ".." if len(path) > 50 else path
            lines.append(f"  {C}{display_path:<50}{R} {count:>8}")

        if result.response_time_percentiles:
            lines.append(f"\n{B}Response Time Percentiles{R}")
            for p_name in ("P50", "P90", "P95", "P99"):
                val = result.response_time_percentiles.get(p_name)
                if val is not None:
                    lines.append(f"  {p_name}: {G}{val:.2f}ms{R}")

        lines.append(f"\n{B}Traffic Statistics{R}")
        lines.append(f"  Total Bytes:        {G}{result.total_bytes:,}{R}")
        lines.append(f"  Avg Response Size:  {G}{result.avg_response_size:,.0f} bytes{R}")

        if result.qps_by_minute:
            lines.append(f"\n{B}QPS by Minute (sample){R}")
            sorted_min = sorted(result.qps_by_minute.items())
            show = sorted_min[:10]
            for minute, count in show:
                qps = count / 60.0
                lines.append(f"  {minute}  {G}{qps:.2f} req/s{R} ({count} req)")
            if len(sorted_min) > 10:
                lines.append(f"  ... ({len(sorted_min) - 10} more minutes)")

        if result.alerts:
            lines.append(f"\n{B}{RD}!! Anomaly Alerts !!{R}")
            for alert in result.alerts:
                ts_str = str(alert.timestamp) if alert.timestamp else "N/A"
                lines.append(f"  {RD}[{alert.anomaly_type}]{R} {ts_str}")
                lines.append(f"    {alert.detail}")
        else:
            lines.append(f"\n{G}No anomalies detected.{R}")

        lines.append(f"\n{B}{'='*60}{R}\n")
        return "\n".join(lines)
