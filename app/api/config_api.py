import datetime
import os
import shutil
from pathlib import Path

from fastapi import APIRouter, UploadFile, File, Form, Header, HTTPException
from fastapi.responses import JSONResponse
from app.config.config import logger, app_config, config_as_dict

router = APIRouter(prefix="/config", tags=["config"])


def _backup_file(src: Path, backup_root: Path) -> str | None:
    if not src.exists():
        return None
    backup_root.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    dst = backup_root / f"{src.name}.{ts}.bak"
    shutil.copy2(src, dst)
    return str(dst)


@router.post("/saml-keys")
async def upload_saml_keys(
    private_key: UploadFile = File(...),
    certificate: UploadFile = File(...),
    key_password: str | None = Form(None),
    x_api_key: str | None = Header(default=None, convert_underscores=False),
):
    key_bytes = await private_key.read()
    cert_bytes = await certificate.read()

    if b"-----BEGIN" not in key_bytes or b"PRIVATE KEY" not in key_bytes:
        raise HTTPException(400, "Private key must be PEM")
    if b"-----BEGIN CERTIFICATE-----" not in cert_bytes:
        raise HTTPException(400, "Certificate must be PEM")

    key_path = Path(app_config.saml_private_key_file)
    cert_path = Path(app_config.saml_cert_file)
    backup_dir = key_path.parent / "backup"

    key_backup = _backup_file(key_path, backup_dir)
    cert_backup = _backup_file(cert_path, backup_dir)

    tmp_k = key_path.with_suffix(key_path.suffix + ".tmp")
    tmp_c = cert_path.with_suffix(cert_path.suffix + ".tmp")
    tmp_k.write_bytes(key_bytes)
    tmp_c.write_bytes(cert_bytes)
    os.replace(tmp_k, key_path)
    os.replace(tmp_c, cert_path)

    try:
        os.chmod(key_path, 0o600)
        os.chmod(cert_path, 0o644)
    except Exception:
        pass

    if key_password is not None:
        app_config.saml_private_key_password = key_password
        try:
            key_path.with_suffix(".pass").write_text(key_password, encoding="utf-8")
        except Exception:
            pass

    logger.info("config.saml_keys.updated", extra={"key_backup": key_backup, "cert_backup": cert_backup})
    return JSONResponse({
        "status": "updated",
        "key_path": str(key_path),
        "cert_path": str(cert_path),
        "backups": {"key": key_backup, "cert": cert_backup},
    })


@router.get("/status")
async def config_status(x_api_key: str | None = Header(default=None, convert_underscores=False)):
    key_path = Path(app_config.saml_private_key_file)
    cert_path = Path(app_config.saml_cert_file)
    res = {
        "files": {
            "key_path": str(key_path),
            "key_exists": key_path.exists(),
            "cert_path": str(cert_path),
            "cert_exists": cert_path.exists(),
        },
        "config": config_as_dict(),
    }
    return JSONResponse(res)


@router.get("/runtime")
async def runtime_config() -> JSONResponse:
    """Expose the JSON configuration currently loaded by the application."""

    return JSONResponse(config_as_dict())
