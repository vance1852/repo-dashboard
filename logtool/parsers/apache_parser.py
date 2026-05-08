import re
from datetime import datetime
from typing import Optional
from logtool.models import LogEntry
from logtool.parsers.base import BaseParser


APACHE_PATTERN = re.compile(
    r'(?P<ip>\S+)\s+\S+\s+\S+\s+'
    r'\[(?P<time>[^\]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<path>\S+)\s+\S+"\s+'
    r'(?P<status>\d{3})\s+(?P<size>\d+)'
    r'(?:\s+"[^"]*"\s+"[^"]*"'
    r'(?:\s+(?P<response_time>[\d.]+))?)?'
)


class ApacheParser(BaseParser):
    def parse_line(self, line: str) -> Optional[LogEntry]:
        m = APACHE_PATTERN.match(line)
        if not m:
            return None
        d = m.groupdict()
        try:
            ts = datetime.strptime(d["time"], "%d/%b/%Y:%H:%M:%S %z")
        except (ValueError, KeyError):
            ts = None
        try:
            status = int(d["status"])
        except (ValueError, KeyError):
            status = 0
        try:
            size = int(d["size"])
        except (ValueError, KeyError):
            size = 0
        rt = None
        if d.get("response_time"):
            try:
                rt = float(d["response_time"])
            except ValueError:
                rt = None
        return LogEntry(
            timestamp=ts,
            ip=d.get("ip", ""),
            method=d.get("method", ""),
            path=d.get("path", ""),
            status=status,
            size=size,
            response_time=rt,
            raw=line,
        )
