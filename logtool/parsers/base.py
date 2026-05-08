from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, List, TextIO


@dataclass
class LogEntry:
    timestamp: Optional[datetime] = None
    ip: Optional[str] = None
    status: Optional[int] = None
    path: Optional[str] = None
    method: Optional[str] = None
    response_time: Optional[float] = None
    bytes: Optional[int] = None
    raw: str = ""


class BaseParser:
    name: str = "base"

    def parse_line(self, line: str) -> Optional[LogEntry]:
        raise NotImplementedError

    def parse_file(self, file_path: str) -> List[LogEntry]:
        entries = []
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if line:
                    entry = self.parse_line(line)
                    if entry:
                        entries.append(entry)
        return entries

    def parse_stream(self, stream: TextIO) -> List[LogEntry]:
        entries = []
        for line in stream:
            line = line.strip()
            if line:
                entry = self.parse_line(line)
                if entry:
                    entries.append(entry)
        return entries
