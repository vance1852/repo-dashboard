import json
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path

try:
    from rich.console import Console
    from rich.table import Table
    from rich.text import Text
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


def _to_serializable(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: _to_serializable(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_serializable(v) for v in obj]
    if isinstance(obj, tuple):
        return list(_to_serializable(v) for v in obj)
    return obj


def format_bytes(num_bytes: int) -> str:
    if num_bytes < 1024:
        return f"{num_bytes} B"
    elif num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.2f} KB"
    elif num_bytes < 1024 * 1024 * 1024:
        return f"{num_bytes / (1024 * 1024):.2f} MB"
    else:
        return f"{num_bytes / (1024 * 1024 * 1024):.2f} GB"


class OutputFormatter:
    def __init__(self, result: Dict[str, Any], alerts: List[Dict[str, Any]]):
        self.result = result
        self.alerts = alerts

    def to_json(self, output_file: str = None) -> str:
        data = {
            "analysis": _to_serializable(self.result),
            "alerts": _to_serializable(self.alerts),
        }
        json_str = json.dumps(data, ensure_ascii=False, indent=2)
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(json_str)
        return json_str

    def to_html(self, output_file: str = None) -> str:
        html = self._build_html()
        if output_file:
            with open(output_file, "w", encoding="utf-8") as f:
                f.write(html)
        return html

    def to_terminal(self):
        if RICH_AVAILABLE:
            self._print_rich()
        else:
            self._print_simple()

    def _print_simple(self):
        print("=" * 60)
        print("日志分析报告")
        print("=" * 60)
        print(f"\n总请求数: {self.result['total_requests']}")
        tr = self.result["time_range"]
        print(f"时间范围: {tr['start']} 至 {tr['end']}")
        print("\n状态码分布:")
        for k, v in self.result["status_distribution"].items():
            print(f"  {k}: {v}")
        print("\nTOP 10 IP:")
        for ip, cnt in self.result["top_ips"]:
            print(f"  {ip}: {cnt}")
        print("\nTOP 10 路径:")
        for path, cnt in self.result["top_paths"]:
            print(f"  {path}: {cnt}")
        rt = self.result["response_time_percentiles"]
        print(f"\n响应时间分布: P50={rt['P50']}, P90={rt['P90']}, P95={rt['P95']}, P99={rt['P99']}")
        traffic = self.result["traffic_stats"]
        print(f"流量统计: 总字节 {traffic['total_bytes']}")
        if self.alerts:
            print("\n警告信息:")
            for alert in self.alerts:
                print(f"  [{alert['type']}] {alert['message']}")

    def _print_rich(self):
        console = Console()
        
        title = Text("日志聚合分析报告", style="bold blue")
        console.print(title, justify="center")
        console.print("=" * 80)

        overview = Table(title="概览", show_header=True, header_style="bold magenta")
        overview.add_column("指标", style="cyan")
        overview.add_column("值")
        overview.add_row("总请求数", str(self.result["total_requests"]))
        tr = self.result["time_range"]
        start_str = str(tr["start"]) if tr["start"] else "N/A"
        end_str = str(tr["end"]) if tr["end"] else "N/A"
        overview.add_row("时间范围", f"{start_str} 至 {end_str}")
        console.print(overview)

        status_table = Table(title="状态码分布", show_header=True, header_style="bold magenta")
        status_table.add_column("状态码", style="cyan")
        status_table.add_column("数量", justify="right")
        status_dist = self.result["status_distribution"]
        status_colors = {"2xx": "green", "3xx": "blue", "4xx": "yellow", "5xx": "red", "other": "white"}
        for code, count in status_dist.items():
            color = status_colors.get(code, "white")
            status_table.add_row(f"[{color}]{code}[/{color}]", str(count))
        console.print(status_table)

        top_ips_table = Table(title="TOP 10 IP", show_header=True, header_style="bold magenta")
        top_ips_table.add_column("排名", style="cyan", justify="right")
        top_ips_table.add_column("IP 地址", style="green")
        top_ips_table.add_column("请求数", justify="right")
        for idx, (ip, cnt) in enumerate(self.result["top_ips"], 1):
            top_ips_table.add_row(str(idx), ip, str(cnt))
        console.print(top_ips_table)

        top_paths_table = Table(title="TOP 10 路径", show_header=True, header_style="bold magenta")
        top_paths_table.add_column("排名", style="cyan", justify="right")
        top_paths_table.add_column("路径", style="green")
        top_paths_table.add_column("请求数", justify="right")
        for idx, (path, cnt) in enumerate(self.result["top_paths"], 1):
            top_paths_table.add_row(str(idx), path, str(cnt))
        console.print(top_paths_table)

        rt_table = Table(title="响应时间分布", show_header=True, header_style="bold magenta")
        rt_table.add_column("百分位", style="cyan")
        rt_table.add_column("响应时间 (秒)")
        rt = self.result["response_time_percentiles"]
        for p in ["P50", "P90", "P95", "P99"]:
            val = rt.get(p)
            rt_table.add_row(p, str(val) if val is not None else "N/A")
        console.print(rt_table)

        traffic_table = Table(title="流量统计", show_header=True, header_style="bold magenta")
        traffic_table.add_column("指标", style="cyan")
        traffic_table.add_column("值")
        ts = self.result["traffic_stats"]
        total_bytes = ts.get("total_bytes", 0)
        avg_bytes = ts.get("avg_bytes")
        traffic_table.add_row("总字节数", format_bytes(total_bytes) if total_bytes else "N/A")
        traffic_table.add_row("平均响应大小", format_bytes(int(avg_bytes)) if avg_bytes else "N/A")
        console.print(traffic_table)

        if self.alerts:
            alert_table = Table(title="异常告警", show_header=True, header_style="bold magenta")
            alert_table.add_column("类型", style="cyan")
            alert_table.add_column("时间", style="yellow")
            alert_table.add_column("详情", style="red")
            for alert in self.alerts:
                alert_table.add_row(alert["type"], alert.get("time", ""), alert["message"])
            console.print(alert_table)

    def _build_html(self) -> str:
        html = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>日志分析报告</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; background: #f5f7fa; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        h1 { text-align: center; color: #2c3e50; margin-bottom: 30px; }
        .section { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
        h2 { color: #3498db; margin-bottom: 15px; border-bottom: 2px solid #3498db; padding-bottom: 10px; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #3498db; color: white; font-weight: bold; }
        tr:hover { background: #f8f9fa; }
        .status-2xx { color: #27ae60; font-weight: bold; }
        .status-3xx { color: #3498db; font-weight: bold; }
        .status-4xx { color: #f39c12; font-weight: bold; }
        .status-5xx { color: #e74c3c; font-weight: bold; }
        .alert { background: #fdecea; border-left: 4px solid #e74c3c; padding: 15px; margin: 10px 0; border-radius: 4px; }
        .alert-type { font-weight: bold; color: #e74c3c; }
        .metric-box { display: flex; gap: 20px; flex-wrap: wrap; }
        .metric { background: #f8f9fa; padding: 15px 20px; border-radius: 6px; min-width: 150px; }
        .metric-label { color: #7f8c8d; font-size: 0.9em; margin-bottom: 5px; }
        .metric-value { font-size: 1.5em; font-weight: bold; color: #2c3e50; }
    </style>
</head>
<body>
    <div class="container">
        <h1>日志聚合分析报告</h1>
"""
        
        tr = self.result["time_range"]
        start_str = str(tr["start"]) if tr["start"] else "N/A"
        end_str = str(tr["end"]) if tr["end"] else "N/A"
        
        html += f"""
        <div class="section">
            <h2>概览</h2>
            <div class="metric-box">
                <div class="metric">
                    <div class="metric-label">总请求数</div>
                    <div class="metric-value">{self.result['total_requests']}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">开始时间</div>
                    <div class="metric-value" style="font-size: 1em;">{start_str}</div>
                </div>
                <div class="metric">
                    <div class="metric-label">结束时间</div>
                    <div class="metric-value" style="font-size: 1em;">{end_str}</div>
                </div>
            </div>
        </div>
"""
        
        status_dist = self.result["status_distribution"]
        html += f"""
        <div class="section">
            <h2>状态码分布</h2>
            <table>
                <thead><tr><th>状态码</th><th>数量</th></tr></thead>
                <tbody>
"""
        for code, count in status_dist.items():
            css_class = f"status-{code.lower()}" if code in ["2xx", "3xx", "4xx", "5xx"] else ""
            html += f"<tr><td class='{css_class}'>{code}</td><td>{count}</td></tr>\n"
        html += "</tbody></table></div>\n"

        top_ips = self.result["top_ips"]
        if top_ips:
            html += f"""
            <div class="section">
                <h2>TOP 10 IP</h2>
                <table>
                    <thead><tr><th>排名</th><th>IP 地址</th><th>请求数</th></tr></thead>
                    <tbody>
"""
            for idx, (ip, cnt) in enumerate(top_ips, 1):
                html += f"<tr><td>{idx}</td><td>{ip}</td><td>{cnt}</td></tr>\n"
            html += "</tbody></table></div>\n"

        top_paths = self.result["top_paths"]
        if top_paths:
            html += f"""
            <div class="section">
                <h2>TOP 10 路径</h2>
                <table>
                    <thead><tr><th>排名</th><th>路径</th><th>请求数</th></tr></thead>
                    <tbody>
"""
            for idx, (path, cnt) in enumerate(top_paths, 1):
                html += f"<tr><td>{idx}</td><td>{path}</td><td>{cnt}</td></tr>\n"
            html += "</tbody></table></div>\n"

        rt = self.result["response_time_percentiles"]
        html += f"""
        <div class="section">
            <h2>响应时间分布</h2>
            <table>
                <thead><tr><th>百分位</th><th>响应时间 (秒)</th></tr></thead>
                <tbody>
"""
        for p in ["P50", "P90", "P95", "P99"]:
            val = rt.get(p)
            html += f"<tr><td>{p}</td><td>{val if val is not None else 'N/A'}</td></tr>\n"
        html += "</tbody></table></div>\n"

        ts = self.result["traffic_stats"]
        total_bytes = ts.get("total_bytes", 0)
        avg_bytes = ts.get("avg_bytes")
        html += f"""
        <div class="section">
            <h2>流量统计</h2>
            <table>
                <thead><tr><th>指标</th><th>值</th></tr></thead>
                <tbody>
                    <tr><td>总字节数</td><td>{format_bytes(total_bytes) if total_bytes else 'N/A'}</td></tr>
                    <tr><td>平均响应大小</td><td>{format_bytes(int(avg_bytes)) if avg_bytes else 'N/A'}</td></tr>
                </tbody>
            </table>
        </div>
"""

        if self.alerts:
            html += f"""
            <div class="section">
                <h2>异常告警</h2>
"""
            for alert in self.alerts:
                html += f"""
                <div class="alert">
                    <span class="alert-type">[{alert['type']}]</span>
                    {alert['message']}
                </div>
"""
            html += "</div>\n"

        html += """
    </div>
</body>
</html>
"""
        return html
