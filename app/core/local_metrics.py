from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
from threading import Lock
from typing import Dict, List


@dataclass
class _HourBucket:
    hour: datetime
    request_count: int = 0
    response_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    total_duration: float = 0.0
    min_duration: float = float("inf")
    max_duration: float = 0.0

    def register_request(self) -> None:
        self.request_count += 1

    def register_response(self, duration: float, success: bool) -> None:
        self.response_count += 1
        if success:
            self.success_count += 1
        else:
            self.failure_count += 1

        self.total_duration += duration
        if duration < self.min_duration:
            self.min_duration = duration
        if duration > self.max_duration:
            self.max_duration = duration

    def to_dict(self) -> Dict[str, float | int | str]:
        avg = self.total_duration / self.response_count if self.response_count else 0.0
        failure_pct = (
            (self.failure_count / self.response_count) * 100 if self.response_count else 0.0
        )
        success_pct = (
            (self.success_count / self.response_count) * 100 if self.response_count else 0.0
        )
        min_d = 0.0 if self.response_count == 0 else self.min_duration
        return {
            "hour": self.hour.isoformat().replace("+00:00", "Z"),
            "requests": self.request_count,
            "responses": self.response_count,
            "success": self.success_count,
            "failure": self.failure_count,
            "success_pct": success_pct,
            "failure_pct": failure_pct,
            "avg_duration": avg,
            "min_duration": min_d,
            "max_duration": self.max_duration,
        }


class RequestMetricsTracker:
    """In-memory tracker for high-level request/response KPIs."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._buckets: Dict[datetime, _HourBucket] = {}

    def record_request(self, started_at: datetime) -> None:
        with self._lock:
            bucket = self._ensure_bucket_locked(started_at)
            bucket.register_request()

    def record_response(self, started_at: datetime, duration: float, status_code: int) -> None:
        success = 200 <= status_code < 400
        with self._lock:
            bucket = self._ensure_bucket_locked(started_at)
            bucket.register_response(duration, success)

    def snapshot(self) -> Dict[str, List[Dict[str, float | int | str]] | Dict[str, float | int]]:
        with self._lock:
            buckets = sorted(self._buckets.values(), key=lambda b: b.hour)
            hours_dict = [b.to_dict() for b in buckets]
            summary = self._build_summary(buckets)

        return {"hours": hours_dict, "summary": summary}

    def _ensure_bucket_locked(self, started_at: datetime) -> _HourBucket:
        if started_at.tzinfo is None:
            started_at = started_at.replace(tzinfo=timezone.utc)
        hour = started_at.astimezone(timezone.utc).replace(
            minute=0, second=0, microsecond=0
        )
        bucket = self._buckets.get(hour)
        if bucket is None:
            bucket = _HourBucket(hour=hour)
            self._buckets[hour] = bucket
        return bucket

    @staticmethod
    def _build_summary(hours: List[_HourBucket]) -> Dict[str, float | int]:
        total_requests = sum(bucket.request_count for bucket in hours)
        total_responses = sum(bucket.response_count for bucket in hours)
        total_success = sum(bucket.success_count for bucket in hours)
        total_failure = sum(bucket.failure_count for bucket in hours)
        avg_duration = (
            sum(bucket.total_duration for bucket in hours) / total_responses
            if total_responses
            else 0.0
        )
        min_duration = (
            min(bucket.min_duration for bucket in hours if bucket.response_count > 0)
            if any(bucket.response_count > 0 for bucket in hours)
            else 0.0
        )
        max_duration = (
            max(bucket.max_duration for bucket in hours if bucket.response_count > 0)
            if any(bucket.response_count > 0 for bucket in hours)
            else 0.0
        )
        failure_pct = (total_failure / total_responses * 100) if total_responses else 0.0
        success_pct = (total_success / total_responses * 100) if total_responses else 0.0

        return {
            "requests": total_requests,
            "responses": total_responses,
            "success": total_success,
            "failure": total_failure,
            "success_pct": success_pct,
            "failure_pct": failure_pct,
            "avg_duration": avg_duration,
            "min_duration": min_duration,
            "max_duration": max_duration,
        }


metrics_tracker = RequestMetricsTracker()


def describe_tracked_metrics() -> List[Dict[str, str]]:
    """Human-readable description of the metrics we expose via the tracker."""

    return [
        {
            "name": "requests",
            "description": "Count of incoming HTTP requests grouped by the hour they were received.",
        },
        {
            "name": "responses",
            "description": "Count of responses issued in the hour, matching the recorded requests.",
        },
        {
            "name": "success",
            "description": "Responses with HTTP status < 400 recorded for the hour.",
        },
        {
            "name": "failure",
            "description": "Responses with HTTP status ≥ 400 recorded for the hour.",
        },
        {
            "name": "success_pct",
            "description": "Percentage of successful responses for the hour.",
        },
        {
            "name": "failure_pct",
            "description": "Percentage of failed responses for the hour.",
        },
        {
            "name": "avg_duration",
            "description": "Average request processing time (seconds) for the hour.",
        },
        {
            "name": "min_duration",
            "description": "Minimum request processing time (seconds) observed in the hour.",
        },
        {
            "name": "max_duration",
            "description": "Maximum request processing time (seconds) observed in the hour.",
        },
    ]
