from __future__ import annotations

from threading import RLock

import structlog

from app.events import create_offline_alert
from app.logging_config import safe_device_id
from app.models import AlertResponse, DeviceCreate, DeviceResponse, DeviceStatus, DeviceSummary
from app.repositories.contracts import DeviceRepository


logger = structlog.get_logger("netpulse")


class DeviceAlreadyExistsError(Exception):
    pass


class DeviceNotFoundError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self.repository = repository
        self._lock = RLock()

    def register(self, device: DeviceCreate) -> DeviceResponse:
        with self._lock:
            if self.repository.get_device(device.device_id) is not None:
                raise DeviceAlreadyExistsError(device.device_id)
            created = self.repository.add_device(DeviceResponse(**device.model_dump()))
            logger.info("device_registered", device_id=safe_device_id(device.device_id))
            return created

    def list(self) -> list[DeviceResponse]:
        with self._lock:
            return self.repository.list_devices()

    def get_device_summary(self) -> DeviceSummary:
        with self._lock:
            devices = self.repository.list_devices()
            return DeviceSummary(
                total_devices=len(devices),
                online_count=sum(device.status == "online" for device in devices),
                offline_count=sum(device.status == "offline" for device in devices),
                device_types=sorted({device.device_type for device in devices}),
            )

    def get(self, device_id: str) -> DeviceResponse:
        with self._lock:
            device = self.repository.get_device(device_id)
            if device is None:
                raise DeviceNotFoundError(device_id)
            return device

    def update_status(self, device_id: str, status: DeviceStatus) -> DeviceResponse:
        with self._lock:
            device = self.get(device_id)
            updated = self.repository.update_status(device_id, status)
            if device.status != status:
                logger.info("device_status_changed", device_id=safe_device_id(device_id),
                            previous_status=device.status, status=status)
            if device.status == "online" and status == "offline":
                create_offline_alert(self.repository, device_id)
                logger.info("offline_alert_created", device_id=safe_device_id(device_id))
            return updated

    def list_alerts(self) -> list[AlertResponse]:
        with self._lock:
            return self.repository.list_alerts()
