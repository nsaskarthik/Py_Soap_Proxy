from datetime import datetime

from fastapi import APIRouter, Query, HTTPException

from app.core.kpi import KPIService
from app.core.kpi_times import KPITimesService
from app.core.local_metrics import metrics_tracker, describe_tracked_metrics
from app.config.config import logger

router = APIRouter(prefix="/metrics", tags=["metrics"])

_kpi = KPIService()
_kpi_times = KPITimesService()


@router.get("/search/daily")
async def daily_counts(date: str = Query(..., description="UTC date (YYYY-MM-DD)")):
    try:
        day = datetime.strptime(date, "%Y-%m-%d")
        return _kpi.daily_counts(day)
    except Exception:
        logger.exception("metrics.daily_counts.failed", extra={"date": date})
        raise HTTPException(status_code=400, detail="Invalid date or query failed")


@router.get("/overall")
async def overall_counts(
    start: str = Query(..., description="UTC start date (YYYY-MM-DD)"),
    end: str = Query(..., description="UTC end date (YYYY-MM-DD)"),
):
    try:
        s = datetime.strptime(start, "%Y-%m-%d")
        e = datetime.strptime(end, "%Y-%m-%d")
        return _kpi.overall_counts(s, e)
    except Exception:
        logger.exception("metrics.overall_counts.failed", extra={"start": start, "end": end})
        raise HTTPException(status_code=400, detail="Invalid dates or query failed")


@router.get("/search/daily-times")
async def daily_times(date: str = Query(..., description="UTC date (YYYY-MM-DD)")):
    try:
        day = datetime.strptime(date, "%Y-%m-%d")
        return {"categories": _kpi_times.daily_times(day)}
    except Exception:
        logger.exception("metrics.daily_times.failed", extra={"date": date})
        raise HTTPException(status_code=400, detail="Invalid date or query failed")


@router.get("/search/overall-times")
async def overall_times(
    start: str = Query(..., description="UTC start date (YYYY-MM-DD)"),
    end: str = Query(..., description="UTC end date (YYYY-MM-DD)"),
):
    try:
        s = datetime.strptime(start, "%Y-%m-%d")
        e = datetime.strptime(end, "%Y-%m-%d")
        return {"categories": _kpi_times.overall_times(s, e)}
    except Exception:
        logger.exception("metrics.overall_times.failed", extra={"start": start, "end": end})
        raise HTTPException(status_code=400, detail="Invalid dates or query failed")


@router.get("/hourly")
async def hourly_metrics():
    """Return in-memory request metrics aggregated per UTC hour."""

    return metrics_tracker.snapshot()


@router.get("/tracked")
async def tracked_metrics_catalogue():
    """Describe the locally collected metrics for documentation purposes."""

    return {"metrics": describe_tracked_metrics()}
