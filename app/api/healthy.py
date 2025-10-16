import time
from fastapi import APIRouter
from app.config.config import logger

router = APIRouter(prefix="/health", tags=["health"])

_start_time = time.time()


@router.get("")
async def health():
    uptime = int(time.time() - _start_time)
    logger.debug("health.checked", extra={"uptime": uptime})
    return {"status": "UP", "uptimeSeconds": uptime}
