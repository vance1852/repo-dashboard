from abc import ABC, abstractmethod
from typing import List, Optional
from logtool.models import LogEntry


class BaseParser(ABC):
    @abstractmethod
    def parse_line(self, line: str) -> Optional[LogEntry]:
        pass

    def parse_file(self, filepath: str) -> List[LogEntry]:
        entries = []
        with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                entry = self.parse_line(line)
                if entry is not None:
                    entries.append(entry)
        return entries
