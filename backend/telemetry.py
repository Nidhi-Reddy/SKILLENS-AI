"""In-process API telemetry (real measurements for the Quality Lab)."""
import threading
import time
from collections import deque

LATENCIES = deque(maxlen=1000)
REQUESTS = {"total": 0, "errors": 0, "started": time.time()}
_lock = threading.Lock()


def record(ms: float, status: int):
    with _lock:
        LATENCIES.append(ms)
        REQUESTS["total"] += 1
        if status >= 500:
            REQUESTS["errors"] += 1


def snapshot():
    with _lock:
        lat = sorted(LATENCIES)
        n = len(lat)
        return {"samples": n, "avg_ms": round(sum(lat) / n, 1) if n else 0.0, "p50_ms": round(lat[n // 2], 1) if n else 0.0,
                "p95_ms": round(lat[min(n - 1, int(n * 0.95))], 1) if n else 0.0, "max_ms": round(lat[-1], 1) if n else 0.0,
                "total_requests": REQUESTS["total"], "server_errors": REQUESTS["errors"], "uptime_s": int(time.time() - REQUESTS["started"])}
