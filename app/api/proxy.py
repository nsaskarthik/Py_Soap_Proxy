from typing import Optional
from fastapi import APIRouter, Request, Query, HTTPException
from fastapi.responses import Response
from app.config import config
from app.config.config import logger
from app.utils.saml_processor import SoapSamlProcessor
from app.utils.soap_utils import forward_to_iris

router = APIRouter()

@router.post("/riayati-hub")
async def soap_endpoint(request: Request, forward: Optional[bool] = Query(None)):
    try:
        soap_env = await request.body()
        if not soap_env:
            raise HTTPException(status_code=400, detail="Empty SOAP body")
        soap_env = soap_env.decode("utf-8")

        logger.info("Proxy request received")
        proc = SoapSamlProcessor(soap_env)
        proc.strip_existing_assertion_signatures()

        logger.info("After Stripping Assertion")
        proc.sign_assertion()
        modified = proc.build()
        logger.info("After adding new signature to the exisitng")

        forward_flag = config.DEFAULT_FORWARD_TO_IRIS if forward is None else forward
        if forward_flag:
            iris_resp = forward_to_iris(modified)
            return Response(content=iris_resp, media_type="application/soap+xml")

        return Response(content=modified, media_type="application/soap+xml")

    except HTTPException:
        raise
    except Exception:
        logger.exception("Processing failed in /Hub/proxy_service")
        raise HTTPException(status_code=500, detail="Internal server error")
