from datetime import timezone

import pytest

from app.models import DeviceCreate
from app.repositories.device_repository import InMemoryDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def service():
    return DeviceService(InMemoryDeviceRepository())


@pytest.fixture
def device():
    return DeviceCreate(
        device_id="RTR-101",
        name="Branch Router",
        device_type="router",
        ip_address="192.168.10.1",
    )


def test_registration_and_listing(service, device):
    created = service.register(device)
    assert created.device_id == "RTR-101"
    assert created.status == "online"
    assert service.get(device.device_id) == created
    assert service.list() == [created]


def test_duplicate_id(service, device):
    service.register(device)
    with pytest.raises(DeviceAlreadyExistsError):
        service.register(device)


def test_missing_device(service):
    with pytest.raises(DeviceNotFoundError):
        service.get("missing")
    with pytest.raises(DeviceNotFoundError):
        service.update_status("missing", "offline")
    assert service.list_alerts() == []


def test_initial_offline_does_not_alert(service, device):
    device.status = "offline"
    service.register(device)
    assert service.list_alerts() == []


def test_online_to_offline_and_repeated_update(service, device):
    service.register(device)
    assert service.update_status(device.device_id, "offline").status == "offline"
    service.update_status(device.device_id, "offline")
    alerts = service.list_alerts()
    assert len(alerts) == 1
    assert alerts[0].device_id == device.device_id
    assert alerts[0].timestamp.utcoffset() == timezone.utc.utcoffset(None)


def test_subsequent_transition_creates_another_alert(service, device):
    service.register(device)
    service.update_status(device.device_id, "offline")
    service.update_status(device.device_id, "online")
    service.update_status(device.device_id, "offline")
    assert len(service.list_alerts()) == 2


def test_repository_results_cannot_mutate_storage(service, device):
    created = service.register(device)
    created.status = "offline"
    listed = service.list()
    listed[0].name = "Modified"
    assert service.get(device.device_id).status == "online"
    assert service.get(device.device_id).name == "Branch Router"
    service.update_status(device.device_id, "offline")
    alerts = service.list_alerts()
    alerts[0].message = "Modified"
    assert service.list_alerts()[0].message != "Modified"


def test_empty_summary(service):
    assert service.get_device_summary().model_dump() == {
        "total_devices": 0,
        "online_count": 0,
        "offline_count": 0,
        "device_types": [],
    }


def test_populated_summary_has_sorted_unique_types(service, device):
    service.register(device)
    service.register(DeviceCreate(
        device_id="SW-102", name="Switch", device_type="switch",
        ip_address="192.168.10.2", status="offline",
    ))
    service.register(DeviceCreate(
        device_id="RTR-103", name="Router", device_type="router",
        ip_address="192.168.10.3",
    ))
    assert service.get_device_summary().model_dump() == {
        "total_devices": 3,
        "online_count": 2,
        "offline_count": 1,
        "device_types": ["router", "switch"],
    }
