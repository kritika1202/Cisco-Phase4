from contextlib import contextmanager

import pytest
from fastapi import Request
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db import database
from app.db.database import Base
from app.models import DeviceCreate
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.services.device_service import (
    DeviceAlreadyExistsError,
    DeviceNotFoundError,
    DeviceService,
)


@pytest.fixture
def unit_of_work(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}", connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))

    @contextmanager
    def open_service(method):
        request = Request({"type": "http", "method": method, "path": "/"})
        with contextmanager(database.get_session)(request) as session:
            yield DeviceService(SQLAlchemyDeviceRepository(session))

    try:
        yield open_service
    finally:
        engine.dispose()


@pytest.fixture
def device():
    return DeviceCreate(
        device_id="RTR-101", name="Branch Router", device_type="router",
        ip_address="192.168.10.1",
    )


def test_persistence_summary_errors_and_alerts(unit_of_work, device):
    with unit_of_work("POST") as service:
        service.register(device)
        service.register(DeviceCreate(
            device_id="SW-102", name="Switch", device_type="switch",
            ip_address="192.168.10.2",
        ))

    with unit_of_work("GET") as service:
        assert service.get(device.device_id).status == "online"
        assert service.get_device_summary().model_dump() == {
            "total_devices": 2, "online_count": 2, "offline_count": 0,
            "device_types": ["router", "switch"],
        }

    with pytest.raises(DeviceAlreadyExistsError):
        with unit_of_work("POST") as service:
            service.register(device)
    with pytest.raises(DeviceNotFoundError):
        with unit_of_work("PATCH") as service:
            service.update_status("missing", "offline")

    with unit_of_work("PATCH") as service:
        service.update_status(device.device_id, "offline")
    with unit_of_work("PATCH") as service:
        service.update_status(device.device_id, "offline")
    with unit_of_work("GET") as service:
        assert service.get(device.device_id).status == "offline"
        assert service.get_device_summary().offline_count == 1
        alerts = service.list_alerts()
        assert len(alerts) == 1 and alerts[0].device_id == device.device_id
        assert alerts[0].timestamp.utcoffset().total_seconds() == 0


def test_status_and_alert_roll_back_together(unit_of_work, device):
    with unit_of_work("POST") as service:
        service.register(device)
    with pytest.raises(RuntimeError, match="simulated failure"):
        with unit_of_work("PATCH") as service:
            service.update_status(device.device_id, "offline")
            assert len(service.list_alerts()) == 1
            with unit_of_work("GET") as observer:
                assert observer.get(device.device_id).status == "online"
                assert observer.list_alerts() == []
            raise RuntimeError("simulated failure")
    with unit_of_work("GET") as service:
        assert service.get(device.device_id).status == "online"
        assert service.list_alerts() == []
