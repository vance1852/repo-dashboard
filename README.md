# LogSight - 日志聚合分析 CLI 工具

一行命令分析日志文件，输出统计报告与异常告警。

## 安装

```bash
pip install -r requirements.txt
pip install -e .
```

## 使用方法

### 基本用法

```bash
# 分析 Nginx 日志（终端彩色输出）
logtool analyze access.log --format nginx

# 分析 Apache 日志
logtool analyze access.log --format apache

# 分析 JSON Lines 日志
logtool analyze app.log --format json

# 使用自定义正则（需指定命名分组）
logtool analyze app.log --format regex --regex '(?P<ip>\S+) \[(?P<time>[^\]]+)\] "(?P<method>\S+) (?P<path>\S+)" (?P<status>\d+) (?P<size>\d+) (?P<response_time>[\d.]+)'
```

### 多文件分析

```bash
logtool analyze access1.log access2.log access3.log --format nginx
```

### 时间段过滤

```bash
logtool analyze access.log --format nginx --start "2024-01-01 00:00" --end "2024-01-02 00:00"
```

### 输出格式

```bash
# 终端彩色表格（默认）
logtool analyze access.log --format nginx --output terminal

# JSON 文件
logtool analyze access.log --format nginx --output json --output-file report.json

# HTML 报告
logtool analyze access.log --format nginx --output html --output-file report.html
```

### 异常检测参数

```bash
# 自定义高频 IP 阈值（默认 1000 次/分钟）
logtool analyze access.log --format nginx --threshold-qps 500

# 自定义 5xx 突增百分比阈值（默认 10%）
logtool analyze access.log --format nginx --surge-pct 5.0

# 自定义响应时间突增检测参数
logtool analyze access.log --format nginx --rt-window 10 --rt-sigma 2.5
```

## 支持的日志格式

| 格式 | 说明 |
|------|------|
| `nginx` | Nginx access log (combined 格式) |
| `apache` | Apache combined log |
| `json` | JSON Lines (每行一个 JSON 对象，字段名可配置) |
| `regex` | 自定义正则 (需提供带命名分组的正则表达式) |

### 正则命名分组

自定义正则支持以下命名分组：

- `ip` / `time` / `timestamp` / `method` / `path` / `status` / `size` / `response_time`

## 统计报告内容

- 总请求数 & 时间范围
- QPS 分布（按分钟/小时聚合）
- HTTP 状态码分布（2xx/3xx/4xx/5xx）
- TOP 10 访问 IP
- TOP 10 请求路径
- 响应时间分布（P50/P90/P95/P99）
- 流量统计（总字节数、平均响应大小）

## 异常检测

- **单 IP 高频访问**：某 IP 在一分钟内请求超过阈值（默认 1000）
- **5xx 错误突增**：某分钟 5xx 占比超过阈值（默认 10%）
- **响应时间突增**：滑动窗口均值 + 3σ 检测

## 运行测试

```bash
pytest tests/ -v
```
