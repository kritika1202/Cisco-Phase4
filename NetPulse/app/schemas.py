from typing import Literal

from pydantic import BaseModel, ConfigDict


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus