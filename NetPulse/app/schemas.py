from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, IPvAnyAddress, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus


class DeviceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    device_type: DeviceType
    ip_address: IPvAnyAddress
    status: DeviceStatus

    @field_validator("name", mode="before")
    @classmethod
    def trim_name(cls, value: object) -> object:
        return value.strip() if isinstance(value, str) else value


class DeviceTypeStatusCount(BaseModel):
    device_type: DeviceType
    status: DeviceStatus
    count: int


class DeviceAlertCount(BaseModel):
    device_id: str
    device_name: str
    alert_count: int


class LatestAlert(BaseModel):
    id: str
    device_id: str
    device_name: str
    message: str
    created_at: datetime


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    device_counts_by_type_and_status: list[DeviceTypeStatusCount]
    total_alerts: int
    alert_counts_per_device: list[DeviceAlertCount]
    devices_with_repeated_alerts: list[DeviceAlertCount]
    latest_alerts: list[LatestAlert]