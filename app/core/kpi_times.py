from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional, List
from app.services.prom import PrometheusClient
from app.config.config import logger


class KPITimesService:
    _LAT_BUCKET = "riayati_search_latency_seconds_bucket"
    _LAT_SUM    = "riayati_search_latency_seconds_sum"
    _LAT_COUNT  = "riayati_search_latency_seconds_count"

    def __init__(self, prom: Optional[PrometheusClient] = None) -> None:
        self.prom = prom or PrometheusClient()

    def daily_times(self, date: datetime) -> List[Dict[str, float]]:
        start = date.replace(tzinfo=timezone.utc)
        end = start + timedelta(days=1)
        return self._times_for_window(int((end - start).total_seconds()), end)

    def overall_times(self, start_date: datetime, end_date: datetime) -> List[Dict[str, float]]:
        start = start_date.replace(tzinfo=timezone.utc)
        end = end_date.replace(tzinfo=timezone.utc) + timedelta(days=1)
        window_s = int((end - start).total_seconds())
        if window_s <= 0:
            logger.warning("kpi_times.overall_times.invalid_window")
            return self._empty_rows()
        return self._times_for_window(window_s, end)

    def _times_for_window(self, window_s: int, eval_at: datetime) -> List[Dict[str, float]]:
        ts = eval_at.timestamp()
        try:
            total = self._read_triplet(window_s, ts, outcome=None)
            success = self._read_triplet(window_s, ts, outcome="pass")
            failure = self._read_triplet(window_s, ts, outcome="fail")
            return [total, success, failure]
        except Exception:
            logger.exception("kpi_times.window_failed")
            return self._empty_rows()

    def _read_triplet(self, window_s: int, ts: float, outcome: Optional[str]) -> Dict[str, float]:
        sel = f'{{outcome="{outcome}"}}' if outcome else ""
        q_avg = f"(sum(rate({self._LAT_SUM}{sel}[{window_s}s])) / sum(rate({self._LAT_COUNT}{sel}[{window_s}s])))"
        q_min = f"histogram_quantile(0.01, sum by (le) (rate({self._LAT_BUCKET}{sel}[{window_s}s])))"
        q_max = f"histogram_quantile(0.99, sum by (le) (rate({self._LAT_BUCKET}{sel}[{window_s}s])))"

        return {
            "category": "total" if not outcome else outcome,
            "avg": self._scalar(q_avg, ts),
            "min": self._scalar(q_min, ts),
            "max": self._scalar(q_max, ts),
        }

    def _scalar(self, query: str, ts: float) -> float:
        try:
            resp = self.prom.instant_query(query, ts)
            data = resp.get("data", {}).get("result", [])
            if not data:
                return 0.0
            return float(data[0]["value"][1])
        except Exception:
            logger.exception("kpi_times.scalar_query_failed", extra={"query": query})
            return 0.0

    @staticmethod
    def _empty_rows() -> List[Dict[str, float]]:
        return [
            {"category": "total", "avg": 0.0, "min": 0.0, "max": 0.0},
            {"category": "pass",  "avg": 0.0, "min": 0.0, "max": 0.0},
            {"category": "fail",  "avg": 0.0, "min": 0.0, "max": 0.0},
        ]
