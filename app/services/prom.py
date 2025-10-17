import os
from typing import Dict, Any, Optional

import requests
from requests import RequestException

from app.config.config import logger


class PrometheusClient:
    """
    Minimal Prometheus HTTP client for instant queries.
    Uses PROMETHEUS_URL env var (default: http://prometheus:9090).
    """

    def __init__(self, base_url: Optional[str] = None, timeout: int = 10) -> None:
        # 👇 this is where the default is set
        self.base_url = base_url or os.getenv("PROMETHEUS_URL", "http://prometheus:9090")
        self.timeout = timeout


    def instant_query(self, query: str, ts: float) -> Dict[str, Any]:
        url = f"{self.base_url}/api/v1/query"
        params = {"query": query, "time": str(ts)}
        try:
            r = requests.get(url, params=params, timeout=self.timeout)
            r.raise_for_status()
            return r.json()
        except RequestException as e:
            logger.warning(
                "prom.query_failed",
                extra={"query": query, "url": url, "error": str(e)},
            )
            # Gracefully degrade when Prometheus is unreachable by returning the
            # shape callers expect (an empty result set).  This allows the
            # metrics endpoints to stay responsive even when no Prometheus
            # server is available locally.
            return {"status": "error", "data": {"result": []}}
