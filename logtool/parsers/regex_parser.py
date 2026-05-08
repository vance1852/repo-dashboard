import re
from datetime import datetime
from typing import Optional

from .base import BaseParser, LogEntry


class RegexParser(BaseParser):
    name = "regex"

    def __init__(self, pattern: str):
        self.pattern = re.compile(pattern)

    def parse_line(self, line: str) -> Optional[LogEntry]:
        match = self.pattern.match(line)
        if not match:
            return None

        groups = match.groupdict()

        timestamp = self._parse_timestamp(groups.get("timestamp"))
        status = self._to_int(groups.get("status"))
        response_time = self._to_float(groups.get("response_time"))
        bytes_val = self._to_int(groups.get("bytes"))

        return LogEntry(
            timestamp=timestamp,
            ip=groups.get("ip"),
            status=status,
            path=groups.get("path"),
            method=groups.get("method"),
            response_time=response_time,
            bytes=bytes_val,
            raw=line,
        )

    def _parse_timestamp(self, ts_str: Optional[str]) -> Optional[datetime]:
        if not ts_str:
            return None
        formats = [
            "%Y-%m-%dT%H:%M:%S",
            "%Y-%m-%dT%H:%M:%S.%f",
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%d %H:%M:%S.%f",
            "%Y-%m-%d",
            "%d/%b/%Y:%H:%M:%S",
            "%d/%b/%Y:%H:%M:%S %z",
        ]
        for fmt in formats:
            try:
                return datetime.strptime(ts_str, fmt)
            except ValueError:
                continue
        return None

    def _to_int(self, val) -> Optional[int]:
        if val is None:
            return None
        try:
            return int(val)
        except (TypeError, ValueError):
            return None

    def _to_float(self, val) -> Optional[float]:
        if val is None:
            return None
        try:
            return float(val)
        except (TypeError, ValueError):
            return None
