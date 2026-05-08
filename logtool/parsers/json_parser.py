import json
from datetime import datetime
from typing import Optional, Dict

from .base import BaseParser, LogEntry


DEFAULT_FIELD_MAP = {
    "timestamp": "timestamp",
    "ip": "ip",
    "status": "status",
    "path": "path",
    "method": "method",
    "response_time": "response_time",
    "bytes": "bytes",
}


class JsonParser(BaseParser):
    name = "json"

    def __init__(self, field_map: Optional[Dict[str, str]] = None):
        self.field_map = field_map or DEFAULT_FIELD_MAP.copy()

    def parse_line(self, line: str) -> Optional[LogEntry]:
        try:
            data = json.loads(line)
        except json.JSONDecodeError:
            return None

        if not isinstance(data, dict):
            return None

        timestamp = self._parse_timestamp(data.get(self.field_map.get("timestamp")))
        status = self._to_int(data.get(self.field_map.get("status")))
        response_time = self._to_float(data.get(self.field_map.get("response_time")))
        bytes_val = self._to_int(data.get(self.field_map.get("bytes")))

        return LogEntry(
            timestamp=timestamp,
            ip=data.get(self.field_map.get("ip")),
            status=status,
            path=data.get(self.field_map.get("path")),
            method=data.get(self.field_map.get("method")),
            response_time=response_time,
            bytes=bytes_val,
            raw=line,
        )

    def _parse_timestamp(self, ts_val) -> Optional[datetime]:
        if ts_val is None:
            return None
        if isinstance(ts_val, (int, float)):
            return datetime.fromtimestamp(ts_val)
        if isinstance(ts_val, str):
            formats = [
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%dT%H:%M:%S.%f",
                "%Y-%m-%dT%H:%M:%S%z",
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M:%S.%f",
            ]
            for fmt in formats:
                try:
                    return datetime.strptime(ts_val, fmt)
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
