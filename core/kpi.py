from __future__ import annotations
from datetime import datetime, timedelta, timezone
from typing import Dict, Optional
from app.services.prom import PrometheusClient
from app.config.config import logger


class KPIService:
    _REQ_TOTAL = "riayati_search_requests_total"  # labels: outcome={pass|fail}

    def __init__(self, prom: Optional[PrometheusClient] = None) -> None:
        self.prom = prom or PrometheusClient()

    def daily_counts(self, date: datetime) -> Dict[str, int]:
        start = date.replace(tzinfo=timezone.utc)
        end = start + timedelta(days=1)
        return self._counts_for_window(int((end - start).total_seconds()), end)

    def overall_counts(self, start_date: datetime, end_date: datetime) -> Dict[str, int]:
        start = start_date.replace(tzinfo=timezone.utc)
        end = end_date.replace(tzinfo=timezone.utc) + timedelta(days=1)
        window_s = int((end - start).total_seconds())
        if window_s <= 0:
            logger.warning("kpi.overall_counts.invalid_window")
            return {"total": 0, "pass": 0, "fail": 0}
        return self._counts_for_window(window_s, end)

    def _counts_for_window(self, window_s: int, eval_at: datetime) -> Dict[str, int]:
        ts = eval_at.timestamp()
        try:
            total = self._scalar(self._q_total(window_s), ts)
            passed = self._scalar(self._q_pass(window_s), ts)
            failed = self._scalar(self._q_fail(window_s), ts)
            return {"total": int(total), "pass": int(passed), "fail": int(failed)}
        except Exception:
            logger.exception("kpi.counts_window_failed")
            return {"total": 0, "pass": 0, "fail": 0}

    def _scalar(self, query: str, ts: float) -> float:
        try:
            resp = self.prom.instant_query(query, ts)
            data = resp.get("data", {}).get("result", [])
            if not data:
                return 0.0
            return float(data[0]["value"][1])
        except Exception:
            logger.exception("kpi.scalar_query_failed", extra={"query": query})
            return 0.0

    def _q_total(self, window_s: int) -> str:
        return f"sum(increase({self._REQ_TOTAL}[{window_s}s]))"

    def _q_pass(self, window_s: int) -> str:
        return f'sum(increase({self._REQ_TOTAL}{{outcome="pass"}}[{window_s}s]))'

    def _q_fail(self, window_s: int) -> str:
        return f'sum(increase({self._REQ_TOTAL}{{outcome="fail"}}[{window_s}s]))'
