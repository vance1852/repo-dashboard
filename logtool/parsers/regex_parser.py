import re
from datetime import datetime
from typing import Optional, Dict
from logtool.models import LogEntry
from logtool.parsers.base import BaseParser


class RegexParser(BaseParser):
    def __init__(self, pattern: str):
        try:
            self.compiled = re.compile(pattern)
        except re.error as e:
            raise ValueError(f"Invalid regex pattern: {e}")

    def parse_line(self, line: str) -> Optional[LogEntry]:
        m = self.compiled.match(line)
        if not m:
            return None
        d = m.groupdict()

        ts = None
        raw_ts = d.get("time") or d.get("timestamp")
        if raw_ts:
            for fmt in (
                "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d %H:%M:%S",
                "%d/%b/%Y:%H:%M:%S %z",
            ):
                try:
                    ts = datetime.strptime(str(raw_ts), fmt)
                    break
                except ValueError:
                    continue

        ip = d.get("ip", "")
        method = d.get("method", "")
        path = d.get("path", "")

        status = 0
        raw_status = d.get("status")
        if raw_status:
            try:
                status = int(raw_status)
            except (ValueError, TypeError):
                status = 0

        size = 0
        raw_size = d.get("size")
        if raw_size:
            try:
                size = int(raw_size)
            except (ValueError, TypeError):
                size = 0

        rt = None
        raw_rt = d.get("response_time")
        if raw_rt:
            try:
                rt = float(raw_rt)
            except (ValueError, TypeError):
                rt = None

        return LogEntry(
            timestamp=ts,
            ip=ip,
            method=method,
            path=path,
            status=status,
            size=size,
            response_time=rt,
            raw=line,
        )
