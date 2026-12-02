from datetime import datetime, timezone

from sqlalchemy import select

from app.models import Alert, Device


def add_alerts(client, alerts):
    session_factory = client.app.state.session_factory
    with session_factory() as session:
        devices = {
            device.ip_address: device.id
            for device in session.scalars(select(Device)).all()
        }
        records = [
            Alert(
                device_id=devices[ip_address],
                message=message,
                created_at=datetime.fromisoformat(created_at).replace(tzinfo=timezone.utc),
            )
            for ip_address, message, created_at in alerts
        ]
        session.add_all(records)
        session.commit()
        return {record.message: record.id for record in records}


def test_grouped_device_totals(client):
    response = client.get("/analytics/devices")

    assert response.status_code == 200
    body = response.json()
    assert (body["total_devices"], body["online_devices"], body["offline_devices"]) == (15, 11, 4)
    assert {
        (row["device_type"], row["status"]): row["count"]
        for row in body["device_counts_by_type_and_status"]
    } == {
        ("router", "offline"): 2,
        ("router", "online"): 3,
        ("server", "offline"): 1,
        ("server", "online"): 4,
        ("switch", "offline"): 1,
        ("switch", "online"): 4,
    }


def test_left_join_counts_alerts_and_includes_devices_without_alerts(client):
    add_alerts(
        client,
        [
            ("192.168.60.11", "Router alert one", "2026-12-01T10:00:00"),
            ("192.168.60.11", "Router alert two", "2026-12-01T11:00:00"),
            ("10.20.60.21", "Switch alert", "2026-12-01T12:00:00"),
        ],
    )

    body = client.get("/analytics/devices").json()
    counts = {row["device_name"]: row["alert_count"] for row in body["alert_counts_per_device"]}

    assert body["total_alerts"] == 3
    assert len(counts) == 15
    assert counts["Cisco-Core-Router-01"] == 2
    assert counts["Cisco-Edge-Switch-01"] == 1
    assert counts["Branch-Router-02"] == 0


def test_inner_join_and_having_return_only_devices_with_repeated_alerts(client):
    add_alerts(
        client,
        [
            ("192.168.60.11", "Router alert one", "2026-12-01T10:00:00"),
            ("192.168.60.11", "Router alert two", "2026-12-01T11:00:00"),
            ("10.20.60.21", "Single switch alert", "2026-12-01T12:00:00"),
        ],
    )

    repeated = client.get("/analytics/devices").json()["devices_with_repeated_alerts"]

    assert repeated == [
        {
            "device_id": repeated[0]["device_id"],
            "device_name": "Cisco-Core-Router-01",
            "alert_count": 2,
        }
    ]


def test_latest_alert_subquery_returns_latest_alert_per_device(client):
    alert_ids = add_alerts(
        client,
        [
            ("192.168.60.11", "Old router alert", "2026-12-01T10:00:00"),
            ("192.168.60.11", "Latest router alert", "2026-12-01T11:00:00"),
            ("10.20.60.21", "Latest switch alert", "2026-12-01T12:00:00"),
        ],
    )

    latest = client.get("/analytics/devices").json()["latest_alerts"]

    assert [row["message"] for row in latest] == ["Latest switch alert", "Latest router alert"]
    assert latest[0]["id"] == alert_ids["Latest switch alert"]
    assert latest[1]["id"] == alert_ids["Latest router alert"]


def test_empty_database_returns_zero_totals_and_empty_alert_results(empty_client):
    response = empty_client.get("/analytics/devices")

    assert response.status_code == 200
    assert response.json() == {
        "total_devices": 0,
        "online_devices": 0,
        "offline_devices": 0,
        "device_counts_by_type_and_status": [],
        "total_alerts": 0,
        "alert_counts_per_device": [],
        "devices_with_repeated_alerts": [],
        "latest_alerts": [],
    }


def test_analytics_endpoint_includes_request_id(client):
    request_id = "analytics-test-request"

    response = client.get("/analytics/devices", headers={"X-Request-ID": request_id})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == request_id