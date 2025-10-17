from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict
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


def _default_cert_path() -> Path:
    if os.name == "nt":
        return Path(r"C:\\Users\\nuthalapati.karthik\\pyenv\\soap_proxy_1\\v1\\saml.crt")
    return Path("/etc/certs/dev_signing_cert.pem")


def _default_key_path() -> Path:
    if os.name == "nt":
        return Path(r"C:\\Users\\nuthalapati.karthik\\pyenv\\soap_proxy_1\\v1\\saml.key")
    return Path("/etc/certs/dev_signing_key.pem")


@dataclass
class _ConfigValues:
    environment: str = "dev"
    saml_cert_file: str = field(default_factory=lambda: str(_default_cert_path()))
    saml_private_key_file: str = field(default_factory=lambda: str(_default_key_path()))
    saml_private_key_password: str | None = None
    iris_soap_url: str = (
        "http://iris-vm.internal:52773/csp/healthshare/hsregistry/HS.IHE.XCPD.InitiatingGateway.Operations.cls"
    )
    default_forward_to_iris: bool = False
    server_host: str = "localhost"
    server_port: int = 8000


class AppConfig:
    """Load application configuration from JSON and expose typed helpers."""

    _KNOWN_FIELDS = {
        "environment",
        "saml_cert_file",
        "saml_private_key_file",
        "saml_private_key_password",
        "iris_soap_url",
        "default_forward_to_iris",
        "server_host",
        "server_port",
    }

    def __init__(self, path: Path | None = None) -> None:
        default_path = Path(__file__).with_name("config.json")
        env_path = os.getenv("CONFIG_JSON")
        self.config_path = Path(env_path) if env_path else (path or default_path)
        self._raw: Dict[str, Any] = {}
        self._values = _ConfigValues()
        self._extras: Dict[str, Any] = {}
        self.reload()

    def reload(self) -> None:
        """Reload configuration from disk."""

        self._raw = self._read_json()
        merged = self._merge_defaults(self._raw)
        self._values = _ConfigValues(**{k: merged[k] for k in self._KNOWN_FIELDS})
        self._extras = {k: v for k, v in merged.items() if k not in self._KNOWN_FIELDS}
        self._log_summary()

    # ------------------------------------------------------------------
    # Loading helpers
    # ------------------------------------------------------------------
    def _merge_defaults(self, raw: Dict[str, Any]) -> Dict[str, Any]:
        defaults = _ConfigValues()
        merged: Dict[str, Any] = {k: getattr(defaults, k) for k in self._KNOWN_FIELDS}
        merged.update(raw)

        merged["environment"] = str(merged.get("environment", defaults.environment)).lower()
        merged["server_port"] = int(merged.get("server_port", defaults.server_port))

        forward_raw = merged.get("default_forward_to_iris", defaults.default_forward_to_iris)
        if isinstance(forward_raw, str):
            merged["default_forward_to_iris"] = forward_raw.strip().lower() in {"1", "true", "yes", "on"}
        else:
            merged["default_forward_to_iris"] = bool(forward_raw)
        return merged

    def _read_json(self) -> Dict[str, Any]:
        if not self.config_path.exists():
            logger.warning("config.json.missing", extra={"path": str(self.config_path)})
            return {}
        try:
            with self.config_path.open("r", encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("Configuration JSON must be an object")
            return data
        except Exception:
            logger.exception("config.json.read_failed", extra={"path": str(self.config_path)})
            return {}

    def _log_summary(self) -> None:
        logger.info("config.loaded", extra={"path": str(self.config_path)})
        logger.info(
            "config.summary",
            extra={
                "environment": self.environment,
                "saml_cert_file": str(self.saml_cert_file),
                "saml_private_key_file": str(self.saml_private_key_file),
                "iris_soap_url": self.iris_soap_url,
                "server_host": self.server_host,
                "server_port": self.server_port,
                "default_forward_to_iris": self.default_forward_to_iris,
            },
        )

    # ------------------------------------------------------------------
    # Public properties
    # ------------------------------------------------------------------
    @property
    def environment(self) -> str:
        return self._values.environment

    @property
    def saml_cert_file(self) -> Path:
        return self._resolve_path(self._values.saml_cert_file)

    @property
    def saml_private_key_file(self) -> Path:
        return self._resolve_path(self._values.saml_private_key_file)

    @property
    def saml_private_key_password(self) -> str | None:
        return self._values.saml_private_key_password

    @saml_private_key_password.setter
    def saml_private_key_password(self, value: str | None) -> None:
        self._values.saml_private_key_password = value

    @property
    def iris_soap_url(self) -> str:
        return self._values.iris_soap_url

    @property
    def default_forward_to_iris(self) -> bool:
        return bool(self._values.default_forward_to_iris)

    @property
    def server_host(self) -> str:
        return self._values.server_host

    @property
    def server_port(self) -> int:
        return int(self._values.server_port)

    def _resolve_path(self, value: str) -> Path:
        path = Path(value)
        if not path.is_absolute():
            path = (self.config_path.parent / path).resolve()
        return path

    # ------------------------------------------------------------------
    # Serialization helpers
    # ------------------------------------------------------------------
    def as_dict(self) -> Dict[str, Any]:
        data = {
            "environment": self.environment,
            "saml_cert_file": str(self.saml_cert_file),
            "saml_private_key_file": str(self.saml_private_key_file),
            "saml_private_key_password": "***" if self.saml_private_key_password else None,
            "iris_soap_url": self.iris_soap_url,
            "default_forward_to_iris": self.default_forward_to_iris,
            "server_host": self.server_host,
            "server_port": self.server_port,
        }
        data.update(self._extras)
        return data


app_config = AppConfig()


def config_as_dict() -> Dict[str, Any]:
    """Public helper for API/UI layers to surface the loaded configuration."""

    return app_config.as_dict()


ENVIRONMENT = app_config.environment
SAML_CERT_FILE = app_config.saml_cert_file
SAML_PRIVATE_KEY_FILE = app_config.saml_private_key_file
SAML_PRIVATE_KEY_PASSWORD = app_config.saml_private_key_password
IRIS_SOAP_URL = app_config.iris_soap_url
DEFAULT_FORWARD_TO_IRIS = app_config.default_forward_to_iris
SERVER_HOST = app_config.server_host
SERVER_PORT = app_config.server_port

if not SAML_CERT_FILE.exists():
    logger.error(f"SAML certificate file does not exist: {SAML_CERT_FILE}")
if not SAML_PRIVATE_KEY_FILE.exists():
    logger.error(f"SAML private key file does not exist: {SAML_PRIVATE_KEY_FILE}")
