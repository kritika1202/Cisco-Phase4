import logging
import re
from typing import Any

import structlog


_SAFE_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_SENSITIVE_FIELDS = {"password", "token", "api_key", "authorization", "secret"}


def safe_device_id(value: object) -> str:
    return value if isinstance(value, str) and _SAFE_ID.fullmatch(value) else "[redacted]"


def redact_sensitive_fields(
    logger: Any, method_name: str, event_dict: dict[str, Any],
) -> dict[str, Any]:
    for key in event_dict:
        if key.lower() in _SENSITIVE_FIELDS:
            event_dict[key] = "***"
    return event_dict


def configure_logging() -> None:
    logger = logging.getLogger("netpulse")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not any(handler.name == "netpulse-json" for handler in logger.handlers):
        handler = logging.StreamHandler()
        handler.set_name("netpulse-json")
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.stdlib.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            redact_sensitive_fields,
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=False,
    )
