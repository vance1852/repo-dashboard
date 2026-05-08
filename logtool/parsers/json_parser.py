import json
from datetime import datetime
from typing import Optional, Dict
from logtool.models import LogEntry
from logtool.parsers.base import BaseParser


DEFAULT_FIELD_MAP = {
    "timestamp": "timestamp",
    "ip": "ip",
    "method": "method",
    "path": "path",
    "status": "status",
    "size": "size",
    "response_time": "response_time",
}


class JsonParser(BaseParser):
    def __init__(self, field_map: Optional[Dict[str, str]] = None):
        self.field_map = field_map or DEFAULT_FIELD_MAP

    def parse_line(self, line: str) -> Optional[LogEntry]:
        try:
            obj = json.loads(line)
        except json.JSONDecodeError:
            return None
        if not isinstance(obj, dict):
            return None

        fm = self.field_map
        ts = None
        raw_ts = obj.get(fm.get("timestamp", "timestamp"), "")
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

        ip = str(obj.get(fm.get("ip", "ip"), ""))
        method = str(obj.get(fm.get("method", "method"), ""))
        path = str(obj.get(fm.get("path", "path"), ""))

        status = 0
        raw_status = obj.get(fm.get("status", "status"), 0)
        try:
            status = int(raw_status)
        except (ValueError, TypeError):
            status = 0

        size = 0
        raw_size = obj.get(fm.get("size", "size"), 0)
        try:
            size = int(raw_size)
        except (ValueError, TypeError):
            size = 0

        rt = None
        raw_rt = obj.get(fm.get("response_time", "response_time"))
        if raw_rt is not None:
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
