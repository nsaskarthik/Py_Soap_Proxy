import sys
import asyncio
from fastapi import FastAPI, Request, Response
from starlette.staticfiles import StaticFiles
from app.config import config
from app.config.config import logger
from app.api import config_api, healthy, proxy
from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from app.api import metrics


REGISTRY = CollectorRegistry()
REQUEST_COUNT = Counter("soap_requests_total", "Total SOAP requests", ["method", "endpoint"], registry=REGISTRY)
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "Latency", ["method", "endpoint"], registry=REGISTRY)

if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


app = FastAPI(title="Riayati_API_Services")
app.mount("/html", StaticFiles(directory="html"), name="html")

app.include_router(proxy.router, prefix="/api/proxy", tags=["Riayati"])
app.include_router(config_api.router, prefix="/api")
app.include_router(healthy.router)
app.include_router(metrics.router)


@app.get("/metrics")
def metrics_endpoint():
    return Response(content=generate_latest(REGISTRY), media_type=CONTENT_TYPE_LATEST)


@app.middleware("http")
async def count_requests(request: Request, call_next):
    endpoint = request.url.path
    method = request.method
    REQUEST_COUNT.labels(method=method, endpoint=endpoint).inc()

    logger.info("Incoming request", extra={"method": method, "endpoint": endpoint})
    with REQUEST_LATENCY.labels(method=method, endpoint=endpoint).time():
        response = await call_next(request)

    logger.info(
        "Response complete",
        extra={"method": method, "endpoint": endpoint, "status": response.status_code},
    )
    return response


if __name__ == "__main__":
    import uvicorn
    logger.info("Starting FastAPI SOAP proxy app with metrics")
    uvicorn.run(
        app,  # <<< pass the object, not "main:app"
        host=config.SERVER_HOST,
        port=config.SERVER_PORT,
        reload=False
    )

