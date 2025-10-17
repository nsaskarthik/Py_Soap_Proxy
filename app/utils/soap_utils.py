import httpx

from app.config.config import logger, app_config


def forward_to_iris(soap_xml: str) -> str:
    headers = {"Content-Type": "text/xml; charset=utf-8"}
    url = app_config.iris_soap_url
    resp = httpx.post(url, data=soap_xml.encode("utf-8"), headers=headers, timeout=30.0)
    logger.info("Forwarded to IRIS: %s -> %s", url, resp.status_code)
    resp.raise_for_status()
    return resp.text
