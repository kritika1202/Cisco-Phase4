import logging
import time
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.analytics import get_device_analytics
from app.database import Base, engine
from app.models import Alert, Device
from app.schemas import DeviceAnalytics, DeviceCreate, DeviceRead, DeviceStatus, DeviceType


DEFAULT_PAGE_SIZE = 20
logger = logging.getLogger("netpulse.requests")
logger.setLevel(logging.INFO)


def get_db(request: Request):
    db: Session = request.app.state.session_factory()
    try:
        yield db
    finally:
        db.close()


def create_app(database_engine: Engine = engine, initialize_database: bool = True) -> FastAPI:
    @asynccontextmanager
    async def lifespan(application: FastAPI):
        if initialize_database:
            Base.metadata.create_all(bind=database_engine)
            for index in Alert.__table__.indexes:
                index.create(bind=database_engine, checkfirst=True)
        application.state.session_factory = sessionmaker(
            autocommit=False, autoflush=False, bind=database_engine
        )
        yield

    application = FastAPI(title="NetPulse API", version="1.0.0", lifespan=lifespan)

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid4())
        request.state.request_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "%s %s %s %.2fms request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            (time.perf_counter() - started) * 1000,
            request_id,
        )
        return response

    @application.get("/devices", response_model=list[DeviceRead])
    def list_devices(
        status: DeviceStatus | None = None,
        device_type: DeviceType | None = None,
        search: str | None = None,
        limit: int | None = Query(default=None, ge=1, le=100),
        offset: int | None = Query(default=None, ge=0),
        db: Session = Depends(get_db),
    ) -> list[Device]:
        query = db.query(Device)
        if status is not None:
            query = query.filter(Device.status == status)
        if device_type is not None:
            query = query.filter(Device.device_type == device_type)
        if search:
            query = query.filter(Device.name.ilike(f"%{search}%"))

        query = query.order_by(Device.id)
        if limit is not None or offset is not None:
            query = query.offset(offset or 0).limit(limit if limit is not None else DEFAULT_PAGE_SIZE)
        return query.all()

    @application.post("/devices", response_model=DeviceRead, status_code=201)
    def create_device(payload: DeviceCreate, db: Session = Depends(get_db)) -> Device:
        ip_address = str(payload.ip_address)
        if db.query(Device.id).filter(Device.ip_address == ip_address).first() is not None:
            raise HTTPException(
                status_code=409,
                detail=f"A device with IP address {ip_address} already exists.",
            )

        device = Device(
            name=payload.name,
            device_type=payload.device_type,
            ip_address=ip_address,
            status=payload.status,
        )
        db.add(device)
        try:
            db.commit()
        except IntegrityError as error:
            db.rollback()
            raise HTTPException(
                status_code=409,
                detail=f"A device with IP address {ip_address} already exists.",
            ) from error
        db.refresh(device)
        return device

    @application.get("/analytics/devices", response_model=DeviceAnalytics)
    def device_analytics(db: Session = Depends(get_db)) -> dict:
        return get_device_analytics(db)

    return application


app = create_app()