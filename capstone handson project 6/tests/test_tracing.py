import json
import logging
import re

import pytest
import structlog
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import main
from app.db import database
from app.db.database import Base, get_session
from app.services.device_service import DeviceService


@pytest.fixture
def client(tmp_path, monkeypatch):
    engine = create_engine(
        f"sqlite:///{tmp_path / 'tracing.db'}", connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(engine)
    monkeypatch.setattr(main, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", sessionmaker(bind=engine))

    def override_session(request: Request):
        yield from get_session(request)

    main.app.dependency_overrides[get_session] = override_session
    try:
        with TestClient(main.app, raise_server_exceptions=False) as test_client:
            yield test_client
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()


@pytest.fixture
def captured_logs(caplog):
    logger = logging.getLogger("netpulse")
    logger.addHandler(caplog.handler)
    try:
        yield caplog
    finally:
        logger.removeHandler(caplog.handler)


def json_events(caplog):
    events = [json.loads(record.getMessage()) for record in caplog.records]
    caplog.clear()
    return events


def test_request_ids_and_validation(client, captured_logs):
    assert re.fullmatch(r"[a-f0-9]{32}", client.get("/health").headers["x-request-id"])
    assert client.get("/health", headers={"X-Request-ID": "lab-trace-1"}).headers["x-request-id"] == "lab-trace-1"
    invalid = client.get("/health", headers={"X-Request-ID": "unsafe secret"})
    assert re.fullmatch(r"[a-f0-9]{32}", invalid.headers["x-request-id"])
    events = json_events(captured_logs)
    assert any(event.get("request_id") == "lab-trace-1" for event in events)
    assert all("unsafe secret" not in json.dumps(event) for event in events)


def test_trace_correlates_status_alert_and_request(client, captured_logs):
    device = {"device_id": "RTR-401", "name": "Router", "device_type": "router",
              "ip_address": "192.168.10.41", "status": "online"}
    assert client.post("/devices", json=device).status_code == 201
    json_events(captured_logs)
    response = client.patch("/devices/RTR-401/status", json={"status": "offline"},
                            headers={"X-Request-ID": "lab-trace-401"})
    assert response.status_code == 200 and response.headers["x-request-id"] == "lab-trace-401"
    events = json_events(captured_logs)
    correlated = [event for event in events if event.get("request_id") == "lab-trace-401"]
    assert {event["event"] for event in correlated} >= {
        "device_status_changed", "offline_alert_created", "request_completed",
    }
    assert all(event.get("level") and event.get("timestamp") for event in correlated)
    assert len([event for event in correlated if event["event"] == "request_completed"]) == 1
    client.patch("/devices/RTR-401/status", json={"status": "offline"})
    assert len(client.get("/alerts").json()) == 1
    assert client.get("/devices/unknown-404", headers={"X-Request-ID": "trace-missing"}).status_code == 404
    events = json_events(captured_logs)
    assert len([event for event in events if event.get("event") == "domain_error"
                and event.get("request_id") == "trace-missing"]) == 1


def test_redaction_masks_fake_secret(client, captured_logs):
    structlog.get_logger("netpulse").info("redaction_probe", token="DEMO-DO-NOT-USE",
                                         device_id="RTR-TEST")
    events = json_events(captured_logs)
    event = next(event for event in events if event["event"] == "redaction_probe")
    assert event["token"] == "***" and event["device_id"] == "RTR-TEST"
    assert "DEMO-DO-NOT-USE" not in json.dumps(events)


def test_unmatched_path_and_query_are_not_logged(client, captured_logs):
    assert client.get("/unknown/DEMO-SECRET?token=DEMO-SECRET").status_code == 404
    events = json_events(captured_logs)
    assert "DEMO-SECRET" not in json.dumps(events)
    assert any(event.get("path") == "[unmatched]" for event in events)


def test_unexpected_error_is_safe_and_traced(client, captured_logs, monkeypatch):
    def fail(self, device_id):
        raise RuntimeError("DEMO-DO-NOT-LOG")

    monkeypatch.setattr(DeviceService, "get", fail)
    response = client.get("/devices/RTR-401", headers={"X-Request-ID": "trace-error"})
    assert response.status_code == 500 and response.headers["x-request-id"] == "trace-error"
    events = json_events(captured_logs)
    assert "DEMO-DO-NOT-LOG" not in json.dumps(events)
    assert any(event.get("event") == "request_failed" and event.get("stack_trace")
               and event.get("request_id") == "trace-error" for event in events)
    assert len([event for event in events if event.get("event") == "request_completed"
                and event.get("request_id") == "trace-error"]) == 1


def test_inventory_filters_and_pagination(client):
    for device_id, name, device_type, status in [
        ("z-1", "Lab Switch", "switch", "offline"),
        ("a-1", "Lab Router", "router", "offline"),
        ("m-1", "Main Router", "router", "online"),
    ]:
        assert client.post("/devices", json={
            "device_id": device_id, "name": name, "device_type": device_type,
            "ip_address": "192.168.1.1", "status": status,
        }).status_code == 201
    assert [device["device_id"] for device in client.get("/devices").json()] == ["a-1", "m-1", "z-1"]
    response = client.get("/devices", params={"status": "offline", "device_type": "router", "search": "LAB"})
    assert [device["device_id"] for device in response.json()] == ["a-1"]
    assert [device["device_id"] for device in client.get("/devices?limit=1&offset=1").json()] == ["m-1"]
    assert len(client.get("/devices?offset=1").json()) == 2
    for query in ("limit=0", "limit=101", "offset=-1"):
        assert client.get(f"/devices?{query}").status_code == 422


def test_seed_is_idempotent_and_preserves_existing(tmp_path, monkeypatch):
    import seed
    from app.db.models import DeviceRow

    engine = create_engine(f"sqlite:///{tmp_path / 'seed.db'}")
    Base.metadata.create_all(engine)
    sessions = sessionmaker(bind=engine)
    monkeypatch.setattr(seed, "engine", engine)
    monkeypatch.setattr(seed, "SessionLocal", sessions)
    with sessions.begin() as session:
        session.add(DeviceRow(device_id="existing", name="Existing", device_type="server",
                              ip_address="10.0.0.1", status="offline"))
    assert seed.seed() == (15, 0)
    assert seed.seed() == (0, 15)
    with sessions() as session:
        assert session.query(DeviceRow).count() == 16
        assert session.get(DeviceRow, "existing").status == "offline"
    engine.dispose()
