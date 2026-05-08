import json
from datetime import datetime
from logtool.models import AggregationResult
from logtool.reporters.base import BaseReporter


class JsonReporter(BaseReporter):
    def report(self, result: AggregationResult) -> str:
        data = {
            "total_requests": result.total_requests,
            "time_range": {
                "start": _dt_str(result.time_range_start),
                "end": _dt_str(result.time_range_end),
            },
            "status_distribution": result.status_distribution,
            "top_ips": [{"ip": ip, "count": count} for ip, count in result.top_ips],
            "top_paths": [{"path": path, "count": count} for path, count in result.top_paths],
            "response_time_percentiles": {
                k: round(v, 3) if v is not None else None
                for k, v in result.response_time_percentiles.items()
            },
            "total_bytes": result.total_bytes,
            "avg_response_size": round(result.avg_response_size, 2),
            "qps_by_minute": result.qps_by_minute,
            "qps_by_hour": result.qps_by_hour,
            "alerts": [
                {
                    "timestamp": _dt_str(a.timestamp),
                    "anomaly_type": a.anomaly_type,
                    "detail": a.detail,
                }
                for a in result.alerts
            ],
        }
        return json.dumps(data, indent=2, ensure_ascii=False)


def _dt_str(dt):
    if dt is None:
        return None
    return dt.isoformat()
