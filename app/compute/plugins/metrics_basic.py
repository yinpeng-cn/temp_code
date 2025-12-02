from __future__ import annotations


class MetricsPlugin:
    def __init__(self) -> None:
        self.data = {
            "submitted_total": 0,
            "completed_total": 0,
            "failed_total": 0,
            "avg_latency_ms": 0.0,
        }

    def on_submit(self) -> None:
        self.data["submitted_total"] += 1

    def on_success(self, latency_ms: float) -> None:
        n = self.data["completed_total"]
        avg = self.data["avg_latency_ms"]
        self.data["avg_latency_ms"] = avg + (latency_ms - avg) / max(n + 1, 1)
        self.data["completed_total"] += 1

    def on_fail(self) -> None:
        self.data["failed_total"] += 1
