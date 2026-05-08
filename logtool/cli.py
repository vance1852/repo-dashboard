import json
import sys
from datetime import datetime
from typing import List, Optional

import click

from . import __version__
from .parsers import (
    NginxParser,
    ApacheParser,
    JsonParser,
    RegexParser,
    BaseParser,
    LogEntry,
)
from .analyzer import Analyzer
from .anomaly import AnomalyDetector
from .output import OutputFormatter


def parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    if not dt_str:
        return None
    formats = [
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d",
        "%Y/%m/%d %H:%M:%S",
        "%Y/%m/%d",
    ]
    for fmt in formats:
        try:
            return datetime.strptime(dt_str, fmt)
        except ValueError:
            continue
    raise click.BadParameter(f"无法解析时间格式: {dt_str}")


def get_parser(
    format_type: str,
    regex: Optional[str],
    json_map: Optional[str],
) -> BaseParser:
    if format_type == "nginx":
        return NginxParser()
    elif format_type == "apache":
        return ApacheParser()
    elif format_type == "json":
        field_map = None
        if json_map:
            try:
                field_map = json.loads(json_map)
            except json.JSONDecodeError:
                raise click.BadParameter("JSON 映射格式错误，请提供有效的 JSON 字符串")
        return JsonParser(field_map=field_map)
    elif format_type == "regex":
        if not regex:
            raise click.BadParameter("使用 regex 格式时必须提供 --regex 参数")
        try:
            return RegexParser(pattern=regex)
        except Exception as e:
            raise click.BadParameter(f"正则表达式错误: {e}")
    else:
        raise click.BadParameter(f"不支持的格式: {format_type}")


@click.group()
@click.version_option(__version__, "--version", "-V")
def main():
    """日志聚合分析 CLI 工具"""
    pass


@main.command()
@click.argument("files", nargs=-1, required=True, type=click.Path(exists=True, dir_okay=False, readable=True))
@click.option(
    "--format", "-f",
    type=click.Choice(["nginx", "apache", "json", "regex"]),
    default="nginx",
    show_default=True,
    help="日志格式",
)
@click.option(
    "--regex", "-r",
    type=str,
    default=None,
    help="自定义正则表达式（用于 regex 格式）",
)
@click.option(
    "--json-map", "-m",
    type=str,
    default=None,
    help="JSON 字段映射，例如: '{\"timestamp\": \"time\", \"status\": \"code\"}'",
)
@click.option(
    "--start", "-s",
    type=str,
    default=None,
    help="开始时间，格式: YYYY-MM-DD HH:MM:SS",
)
@click.option(
    "--end", "-e",
    type=str,
    default=None,
    help="结束时间，格式: YYYY-MM-DD HH:MM:SS",
)
@click.option(
    "--output", "-o",
    type=click.Choice(["terminal", "json", "html"]),
    default="terminal",
    show_default=True,
    help="输出格式",
)
@click.option(
    "--output-file",
    type=click.Path(writable=True),
    default=None,
    help="输出文件路径（json/html 格式时使用）",
)
@click.option(
    "--threshold-qps",
    type=int,
    default=1000,
    show_default=True,
    help="单 IP 高频访问阈值（次/分钟）",
)
@click.option(
    "--threshold-5xx",
    type=float,
    default=10.0,
    show_default=True,
    help="5xx 错误突增阈值（百分比）",
)
def analyze(
    files: List[str],
    format: str,
    regex: Optional[str],
    json_map: Optional[str],
    start: Optional[str],
    end: Optional[str],
    output: str,
    output_file: Optional[str],
    threshold_qps: int,
    threshold_5xx: float,
):
    """分析日志文件并生成统计报告"""
    parser = get_parser(format, regex, json_map)

    start_dt = parse_datetime(start)
    end_dt = parse_datetime(end)

    all_entries: List[LogEntry] = []
    for file_path in files:
        try:
            entries = parser.parse_file(file_path)
            all_entries.extend(entries)
        except Exception as e:
            click.echo(f"警告: 解析文件 {file_path} 时出错: {e}", err=True)
            continue

    if not all_entries:
        click.echo("没有解析到有效的日志条目", err=True)
        sys.exit(1)

    analyzer = Analyzer(all_entries, start=start_dt, end=end_dt)
    result = analyzer.analyze()

    detector = AnomalyDetector(
        analyzer.entries,
        threshold_qps=threshold_qps,
        threshold_5xx_percent=threshold_5xx,
    )
    alerts = detector.detect_all()

    formatter = OutputFormatter(result, alerts)

    if output == "terminal":
        formatter.to_terminal()
    elif output == "json":
        default_out = "log_report.json" if not output_file else output_file
        json_str = formatter.to_json(default_out)
        if not output_file:
            click.echo(json_str)
        else:
            click.echo(f"报告已保存到: {output_file}")
    elif output == "html":
        default_out = "log_report.html" if not output_file else output_file
        formatter.to_html(default_out)
        click.echo(f"报告已保存到: {default_out}")


if __name__ == "__main__":
    main()
