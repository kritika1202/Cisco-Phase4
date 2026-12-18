from typing import Annotated, Union

from fastapi import APIRouter, Depends, Query, status
import structlog

from app.db.dependencies import get_device_service
from app.logging_config import safe_device_id
from app.models import (
    AlertResponse,
    DeviceCreate,
    DeviceResponse,
    DeviceSummary,
    DeviceStatus,
    DeviceType,
    ProbeResponse,
    StatusUpdate,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe


router = APIRouter()
ServiceDependency = Annotated[DeviceService, Depends(get_device_service)]
logger = structlog.get_logger("netpulse")
DEFAULT_PAGE_SIZE = 10


@router.post(
    "/devices",
    response_model=DeviceResponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Device ID already exists"}},
)
def register_device(device: DeviceCreate, service: ServiceDependency) -> DeviceResponse:
    logger.info("device_registration_requested", device_id=safe_device_id(device.device_id))
    return service.register(device)


@router.get("/devices", response_model=list[DeviceResponse])
def list_devices(
    service: ServiceDependency,
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: str | None = None,
    limit: Annotated[int | None, Query(ge=1, le=100)] = None,
    offset: Annotated[int | None, Query(ge=0)] = None,
) -> list[DeviceResponse]:
    devices = service.list()
    if status is not None:
        devices = [device for device in devices if device.status == status]
    if device_type is not None:
        devices = [device for device in devices if device.device_type == device_type]
    if search:
        term = search.casefold()
        devices = [
            device for device in devices
            if any(term in value.casefold() for value in
                   (device.device_id, device.name, str(device.ip_address)))
        ]
    devices.sort(key=lambda device: device.device_id)
    if limit is None and offset is None:
        return devices
    start = offset or 0
    return devices[start:start + (limit if limit is not None else DEFAULT_PAGE_SIZE)]


@router.get("/devices/summary", response_model=DeviceSummary)
def device_summary(service: ServiceDependency) -> DeviceSummary:
    return service.get_device_summary()


@router.get(
    "/devices/{device_id}",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def get_device(device_id: str, service: ServiceDependency) -> DeviceResponse:
    return service.get(device_id)


@router.patch(
    "/devices/{device_id}/status",
    response_model=DeviceResponse,
    responses={404: {"description": "Device not found"}},
)
def update_device_status(
    device_id: str, update: StatusUpdate, service: ServiceDependency,
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


def existing_device_id(device_id: str, service: ServiceDependency) -> str:
    service.get(device_id)
    return device_id


@router.get(
    "/devices/{device_id}/probe",
    response_model=ProbeResponse,
    responses={404: {"description": "Device not found"}},
)
async def probe_device(
    device_id: Annotated[str, Depends(existing_device_id)],
) -> dict[str, Union[str, bool]]:
    return await simulate_device_probe(device_id)


@router.get("/alerts", response_model=list[AlertResponse])
def list_alerts(service: ServiceDependency) -> list[AlertResponse]:
    return service.list_alerts()


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
