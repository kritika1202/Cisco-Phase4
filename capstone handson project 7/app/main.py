from contextlib import asynccontextmanager
import re
import time
import traceback
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
import structlog

from app.db import models
from app.db.database import Base, engine
from app.logging_config import configure_logging, safe_device_id
from app.routes.devices import router
from app.routes.analytics import router as analytics_router
from app.services.device_service import DeviceAlreadyExistsError, DeviceNotFoundError


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="NetPulse Hands-on 7", lifespan=lifespan)
app.include_router(router)
app.include_router(analytics_router)
logger = structlog.get_logger("netpulse")
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


@app.middleware("http")
async def request_context(request: Request, call_next):
    structlog.contextvars.clear_contextvars()
    supplied = request.headers.get("X-Request-ID", "")
    request_id = supplied if _SAFE_REQUEST_ID.fullmatch(supplied) else uuid4().hex
    request.state.request_id = request_id
    structlog.contextvars.bind_contextvars(request_id=request_id)
    started = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        response.headers["X-Request-ID"] = request_id
        return response
    except Exception as exc:
        frames = [
            {"file": Path(frame.filename).name, "line": frame.lineno, "function": frame.name}
            for frame in traceback.extract_tb(exc.__traceback__)
        ]
        logger.error("request_failed", error_type=type(exc).__name__, stack_trace=frames)
        raise
    finally:
        route = request.scope.get("route")
        logger.info(
            "request_completed", method=request.method,
            path=getattr(route, "path", "[unmatched]"),
            status_code=status_code,
            duration_ms=round((time.perf_counter() - started) * 1000, 3),
        )
        structlog.contextvars.clear_contextvars()


@app.exception_handler(DeviceAlreadyExistsError)
async def duplicate_device_handler(request: Request, exc: DeviceAlreadyExistsError) -> JSONResponse:
    logger.warning("domain_error", error_type="DeviceAlreadyExistsError",
                   device_id=safe_device_id(exc.args[0] if exc.args else None))
    return JSONResponse(status_code=409, content={"detail": "Device ID already exists"})


@app.exception_handler(DeviceNotFoundError)
async def missing_device_handler(request: Request, exc: DeviceNotFoundError) -> JSONResponse:
    logger.warning("domain_error", error_type="DeviceNotFoundError",
                   device_id=safe_device_id(exc.args[0] if exc.args else None))
    return JSONResponse(status_code=404, content={"detail": "Device not found"})


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception) -> PlainTextResponse:
    return PlainTextResponse(
        "Internal Server Error", status_code=500,
        headers={"X-Request-ID": request.state.request_id},
    )
