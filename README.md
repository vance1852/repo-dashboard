# LogTool - 日志聚合分析 CLI 工具

一个基于 Python 的日志分析工具，支持多种日志格式解析、聚合统计、异常检测和多种输出格式。

## 功能特性

- **多格式解析**：支持 Nginx access log、Apache combined log、JSON lines、自定义正则模式
- **聚合统计**：总请求数、时间范围、QPS 分布、状态码分布、TOP IP、TOP 路径、响应时间分布、流量统计
- **异常检测**：单 IP 高频访问、5xx 错误突增、响应时间突增
- **时间段过滤**：支持 --start 和 --end 参数
- **多格式输出**：终端彩色表格、JSON、HTML

## 安装

```bash
pip install -r requirements.txt
pip install -e .
```

## 使用示例

### 分析 Nginx 日志
```bash
logtool analyze access.log --format nginx
```

### 分析 Apache 日志并输出 JSON
```bash
logtool analyze apache.log --format apache --output json
```

### 分析 JSON 日志（带字段映射）
```bash
logtool analyze app.log --format json --json-map '{"timestamp": "time", "status": "code"}'
```

### 自定义正则解析
```bash
logtool analyze custom.log --format regex --regex '^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) (?P<ip>\S+) (?P<status>\d+)$'
```

### 时间段过滤
```bash
logtool analyze access.log --format nginx --start "2024-01-01 00:00" --end "2024-01-02 00:00"
```

### 异常检测阈值配置
```bash
logtool analyze access.log --format nginx --threshold-qps 500 --threshold-5xx 20.0
```

## 支持的日志格式

### Nginx combined 格式
```
$remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent "$http_referer" "$http_user_agent"
```

### Apache combined 格式
```
%h %l %u %t \"%r\" %>s %b \"%{Referer}i\" \"%{User-Agent}i\"
```

### JSON lines 格式
每行一个 JSON 对象，字段名可通过 `--json-map` 配置映射。默认字段映射：
- `timestamp` - 时间戳
- `ip` - IP 地址
- `status` - 状态码
- `path` - 请求路径
- `method` - 请求方法
- `response_time` - 响应时间（秒）
- `bytes` - 响应字节数

### 自定义正则
使用命名分组捕获字段，支持的字段名：
- `timestamp` - 时间戳
- `ip` - IP 地址
- `status` - 状态码
- `path` - 请求路径
- `method` - HTTP 方法
- `response_time` - 响应时间
- `bytes` - 响应大小

## 输出格式

- `terminal` - 默认，彩色表格
- `json` - JSON 文件
- `html` - HTML 报告

## 运行测试

```bash
pytest tests/ -v
```
