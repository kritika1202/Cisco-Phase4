import pytest

from app.main import DEFAULT_PAGE_SIZE
from app.models import Device


def test_filters_devices_by_status_type_and_name(client):
    response = client.get(
        "/devices", params={"status": "offline", "device_type": "router", "search": "branch"}
    )

    assert response.status_code == 200
    assert [(device["name"], device["ip_address"]) for device in response.json()] == [
        ("Branch-Router-02", "192.168.60.12")
    ]


def test_combined_filters_can_return_empty_list(client):
    response = client.get(
        "/devices",
        params={"status": "offline", "device_type": "server", "search": "router"},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_create_device_generates_id_and_persists_record(client):
    payload = {
        "name": "Registered-Server",
        "device_type": "server",
        "ip_address": "203.0.113.42",
        "status": "online",
    }

    response = client.post("/devices", json=payload)

    assert response.status_code == 201
    created = response.json()
    assert created["name"] == payload["name"]
    assert created["device_type"] == payload["device_type"]
    assert created["ip_address"] == payload["ip_address"]
    assert created["status"] == payload["status"]
    assert created["id"]
    assert len(created["id"]) == 36
    assert client.get("/devices", params={"search": "Registered-Server"}).json() == [created]


def test_create_device_trims_name(client):
    response = client.post(
        "/devices",
        json={
            "name": "  New-Router  ",
            "device_type": "router",
            "ip_address": "203.0.113.43",
            "status": "offline",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "New-Router"


def test_create_device_rejects_duplicate_ip(client):
    response = client.post(
        "/devices",
        json={
            "name": "Duplicate-IP",
            "device_type": "router",
            "ip_address": "192.168.60.11",
            "status": "online",
        },
    )

    assert response.status_code == 409
    assert "192.168.60.11" in response.json()["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"device_type": "router", "ip_address": "203.0.113.44", "status": "online"},
        {"name": "   ", "device_type": "router", "ip_address": "203.0.113.44", "status": "online"},
        {"name": "Bad-Type", "device_type": "firewall", "ip_address": "203.0.113.44", "status": "online"},
        {"name": "Bad-IP", "device_type": "router", "ip_address": "not-an-ip", "status": "online"},
        {"name": "Bad-Status", "device_type": "router", "ip_address": "203.0.113.44", "status": "unknown"},
        {"id": "client-id", "name": "Client-ID", "device_type": "router", "ip_address": "203.0.113.44", "status": "online"},
    ],
)
def test_create_device_rejects_invalid_payloads(client, payload):
    response = client.post("/devices", json=payload)

    assert response.status_code == 422


def test_devices_are_sorted_by_id_before_pagination(client):
    all_devices = client.get("/devices").json()
    page = client.get("/devices", params={"limit": 4, "offset": 3}).json()

    assert [device["id"] for device in all_devices] == sorted(
        device["id"] for device in all_devices
    )
    assert [device["id"] for device in page] == [
        device["id"] for device in all_devices[3:7]
    ]


def test_offset_without_limit_uses_default_page_size(client):
    session_factory = client.app.state.session_factory
    with session_factory() as session:
        session.add_all(
            [
                Device(
                    name=f"Extra-Device-{index:02}",
                    device_type="server",
                    ip_address=f"10.99.0.{index}",
                    status="online",
                )
                for index in range(1, 13)
            ]
        )
        session.commit()

    response = client.get("/devices", params={"offset": 2})

    assert response.status_code == 200
    assert len(response.json()) == DEFAULT_PAGE_SIZE


@pytest.mark.parametrize(
    "params",
    [
        {"status": "unknown"},
        {"device_type": "firewall"},
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_invalid_query_parameters_return_422(client, params):
    response = client.get("/devices", params=params)

    assert response.status_code == 422


def test_request_id_is_returned_and_propagates_supplied_value(client):
    supplied_id = "capstone-test-request"

    response = client.get("/devices", headers={"X-Request-ID": supplied_id})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == supplied_id


def test_request_id_is_generated_when_not_supplied(client):
    response = client.get("/devices")

    assert response.status_code == 200
    assert response.headers["X-Request-ID"]


def test_request_is_logged_with_request_id(client, caplog):
    request_id = "logged-test-request"

    with caplog.at_level("INFO", logger="netpulse.requests"):
        client.get("/devices", headers={"X-Request-ID": request_id})

    assert any("GET /devices 200" in message and request_id in message for message in caplog.messages)