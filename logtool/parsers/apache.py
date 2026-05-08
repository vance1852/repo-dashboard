import re
from datetime import datetime
from typing import Optional

from .base import BaseParser, LogEntry


APACHE_COMBINED_PATTERN = (
    r'^(?P<ip>\S+)\s+(?P<ident>\S+)\s+(?P<user>\S+)\s+'
    r'\[(?P<timestamp>[^\]]+)\]\s+'
    r'"(?P<method>\S+)\s+(?P<path>\S+)\s+(?P<protocol>\S+)"\s+'
    r'(?P<status>\d+)\s+'
    r'(?P<bytes>\d+|-)\s+'
    r'"(?P<referer>[^"]*)"\s+'
    r'"(?P<user_agent>[^"]*)"$'
)


class ApacheParser(BaseParser):
    name = "apache"

    def __init__(self):
        self.pattern = re.compile(APACHE_COMBINED_PATTERN)

    def parse_line(self, line: str) -> Optional[LogEntry]:
        match = self.pattern.match(line)
        if not match:
            return None

        groups = match.groupdict()

        timestamp = self._parse_timestamp(groups.get("timestamp"))
        status = int(groups.get("status")) if groups.get("status") else None
        
        bytes_str = groups.get("bytes")
        bytes_val = int(bytes_str) if bytes_str and bytes_str != "-" else None

        return LogEntry(
            timestamp=timestamp,
            ip=groups.get("ip"),
            status=status,
            path=groups.get("path"),
            method=groups.get("method"),
            bytes=bytes_val,
            raw=line,
        )

    def _parse_timestamp(self, ts_str: str) -> Optional[datetime]:
        if not ts_str:
            return None
        formats = [
            "%d/%b/%Y:%H:%M:%S %z",
            "%d/%b/%Y:%H:%M:%S",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(ts_str, fmt)
            except ValueError:
                continue
        return None
