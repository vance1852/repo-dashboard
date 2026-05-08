import argparse
import sys
from datetime import datetime

from logtool.parsers import get_parser
from logtool.aggregator import aggregate
from logtool.anomaly import detect_all
from logtool.reporters import get_reporter


def parse_datetime(s: str) -> datetime:
    for fmt in (
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    raise ValueError(f"Cannot parse datetime: {s}")


def cmd_analyze(args):
    parser = get_parser(args.format, regex=args.regex)
    all_entries = []
    for filepath in args.files:
        entries = parser.parse_file(filepath)
        all_entries.extend(entries)

    if not all_entries:
        print("No log entries parsed. Check your files and format.", file=sys.stderr)
        return 1

    if args.start or args.end:
        filtered = []
        for e in all_entries:
            if e.timestamp is None:
                continue
            if args.start and e.timestamp < args.start_dt:
                continue
            if args.end and e.timestamp > args.end_dt:
                continue
            filtered.append(e)
        all_entries = filtered

    if not all_entries:
        print("No log entries in the specified time range.", file=sys.stderr)
        return 1

    result = aggregate(all_entries)
    alerts = detect_all(
        all_entries,
        ip_threshold=args.threshold_qps,
        surge_pct=args.surge_pct,
        rt_window=args.rt_window,
        rt_sigma=args.rt_sigma,
    )
    result.alerts = alerts

    reporter = get_reporter(args.output)
    output = reporter.report(result)

    if args.output == "json":
        outfile = args.output_file or "logsight_report.json"
        with open(outfile, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"JSON report saved to {outfile}")
    elif args.output == "html":
        outfile = args.output_file or "logsight_report.html"
        with open(outfile, "w", encoding="utf-8") as f:
            f.write(output)
        print(f"HTML report saved to {outfile}")
    else:
        print(output)

    return 0


def main():
    parser = argparse.ArgumentParser(
        prog="logtool",
        description="LogSight - Log Aggregation & Analysis CLI Tool",
    )
    subparsers = parser.add_subparsers(dest="command")

    analyze_parser = subparsers.add_parser("analyze", help="Analyze log files")
    analyze_parser.add_argument("files", nargs="+", help="Log files to analyze")
    analyze_parser.add_argument(
        "--format",
        choices=["nginx", "apache", "json", "regex"],
        required=True,
        help="Log format",
    )
    analyze_parser.add_argument("--regex", default=None, help="Regex pattern with named groups (required for --format regex)")
    analyze_parser.add_argument("--start", default=None, help="Start time filter (e.g. '2024-01-01 00:00')")
    analyze_parser.add_argument("--end", default=None, help="End time filter (e.g. '2024-01-02 00:00')")
    analyze_parser.add_argument(
        "--output",
        choices=["terminal", "json", "html"],
        default="terminal",
        help="Output format (default: terminal)",
    )
    analyze_parser.add_argument("--output-file", default=None, help="Output file path (for json/html)")
    analyze_parser.add_argument("--threshold-qps", type=int, default=1000, help="High-freq IP threshold (default: 1000 req/min)")
    analyze_parser.add_argument("--surge-pct", type=float, default=10.0, help="5xx surge percentage threshold (default: 10%%)")
    analyze_parser.add_argument("--rt-window", type=int, default=5, help="Response time sliding window size (default: 5)")
    analyze_parser.add_argument("--rt-sigma", type=float, default=3.0, help="Response time sigma multiplier (default: 3.0)")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 1

    if args.command == "analyze":
        if args.start:
            args.start_dt = parse_datetime(args.start)
        else:
            args.start_dt = None
        if args.end:
            args.end_dt = parse_datetime(args.end)
        else:
            args.end_dt = None
        return cmd_analyze(args)

    return 0


if __name__ == "__main__":
    sys.exit(main())
