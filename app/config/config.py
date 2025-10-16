import os
from pathlib import Path
import logging

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)  # ensure full path exists

LOG_FILE = LOG_DIR / "config.log"

_root = logging.getLogger()
if not _root.handlers:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )

logger = logging.getLogger("config")

ENVIRONMENT = os.getenv("ENVIRONMENT", "dev").lower()

default_cert_path = (
    Path("/etc/certs/dev_signing_cert.pem")
    if os.name != "nt"
    else Path(r"C:\Users\nuthalapati.karthik\pyenv\soap_proxy_1\v1\saml.crt")
)
default_key_path = (
    Path("/etc/certs/dev_signing_key.pem")
    if os.name != "nt"
    else Path(r"C:\Users\nuthalapati.karthik\pyenv\soap_proxy_1\v1\saml.key")
)

SAML_CERT_FILE = Path(os.getenv("SAML_CERT_FILE", str(default_cert_path)))
SAML_PRIVATE_KEY_FILE = Path(os.getenv("SAML_PRIVATE_KEY_FILE", str(default_key_path)))
SAML_PRIVATE_KEY_PASSWORD = os.getenv("SAML_PRIVATE_KEY_PASSWORD", None)

if not SAML_CERT_FILE.exists():
    logger.error(f"SAML certificate file does not exist: {SAML_CERT_FILE}")
if not SAML_PRIVATE_KEY_FILE.exists():
    logger.error(f"SAML private key file does not exist: {SAML_PRIVATE_KEY_FILE}")

IRIS_SOAP_URL = os.getenv(
    "IRIS_SOAP_URL",
    "http://iris-vm.internal:52773/csp/healthshare/hsregistry/HS.IHE.XCPD.InitiatingGateway.Operations.cls"
)

DEFAULT_FORWARD_TO_IRIS = os.getenv("DEFAULT_FORWARD_TO_IRIS", "false").lower() == "true"

SERVER_HOST = os.getenv("SERVER_HOST", "localhost")
SERVER_PORT = int(os.getenv("SERVER_PORT", "8000"))

logger.info(f"Environment: {ENVIRONMENT}")
logger.info(f"SAML_CERT_FILE: {SAML_CERT_FILE}")
logger.info(f"SAML_PRIVATE_KEY_FILE: {SAML_PRIVATE_KEY_FILE}")
logger.info(f"IRIS_SOAP_URL: {IRIS_SOAP_URL}")
logger.info(f"SERVER running on {SERVER_HOST}:{SERVER_PORT}")
logger.info(f"DEFAULT_FORWARD_TO_IRIS={DEFAULT_FORWARD_TO_IRIS}")
