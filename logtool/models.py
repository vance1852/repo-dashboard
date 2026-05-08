from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class LogEntry:
    timestamp: Optional[datetime] = None
    ip: str = ""
    method: str = ""
    path: str = ""
    status: int = 0
    size: int = 0
    response_time: Optional[float] = None
    raw: str = ""


@dataclass
class AnomalyAlert:
    timestamp: Optional[datetime] = None
    anomaly_type: str = ""
    detail: str = ""


@dataclass
class AggregationResult:
    total_requests: int = 0
    time_range_start: Optional[datetime] = None
    time_range_end: Optional[datetime] = None
    qps_by_minute: dict = field(default_factory=dict)
    qps_by_hour: dict = field(default_factory=dict)
    status_distribution: dict = field(default_factory=dict)
    top_ips: list = field(default_factory=list)
    top_paths: list = field(default_factory=list)
    response_time_percentiles: dict = field(default_factory=dict)
    total_bytes: int = 0
    avg_response_size: float = 0.0
    alerts: list = field(default_factory=list)
