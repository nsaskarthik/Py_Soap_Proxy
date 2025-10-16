import httpx

from app.config import config
from app.config.config import logger


def forward_to_iris(soap_xml: str) -> str:
    headers = {"Content-Type": "text/xml; charset=utf-8"}
    url = config.IRIS_SOAP_URL
    resp = httpx.post(url, data=soap_xml.encode("utf-8"), headers=headers, timeout=30.0)
    logger.info("Forwarded to IRIS: %s -> %s", url, resp.status_code)
    resp.raise_for_status()
    return resp.text
