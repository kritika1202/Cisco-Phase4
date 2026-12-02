from datetime import datetime, timezone

from sqlalchemy import select

from app.analytics import get_device_analytics
from app.models import Alert, Device
from scripts.seed_demo_alerts import (
    DEMO_ALERT_IDS,
    DEMO_ALERT_MARKER,
    cleanup_demo_alerts,
    demo_alert_id,
    seed_demo_alerts,
)


def test_demo_alerts_are_idempotent_reversible_and_analytics_visible(client):
    database_engine = client.app.state.session_factory.kw["bind"]
    session_factory = client.app.state.session_factory
    with session_factory() as session:
        device_rows_before = [
            (device.id, device.name, device.ip_address, device.device_type, device.status)
            for device in session.scalars(select(Device).order_by(Device.id)).all()
        ]
        branch_router = session.scalar(select(Device).where(Device.ip_address == "192.168.60.12"))
        existing_alert = Alert(
            id="existing-operator-alert",
            device_id=branch_router.id,
            message="Operator-maintained alert; not demo data.",
            created_at=datetime(2026, 12, 2, 7, 0, tzinfo=timezone.utc),
        )
        session.add(existing_alert)
        session.commit()

    assert seed_demo_alerts(database_engine) == (4, 0)
    assert seed_demo_alerts(database_engine) == (0, 4)
    with session_factory() as session:
        seeded_ids = set(
            session.scalars(select(Alert.id).where(Alert.id.in_(DEMO_ALERT_IDS))).all()
        )
    assert seeded_ids == set(DEMO_ALERT_IDS)

    response = client.get("/analytics/devices")
    assert response.status_code == 200
    analytics = response.json()
    assert analytics["total_alerts"] == 5
    assert analytics["devices_with_repeated_alerts"] == [
        {
            "device_id": analytics["devices_with_repeated_alerts"][0]["device_id"],
            "device_name": "Cisco-Core-Router-01",
            "alert_count": 2,
        }
    ]
    assert [alert["message"] for alert in analytics["latest_alerts"]] == [
        f"{DEMO_ALERT_MARKER} Core router packet loss detected.",
        f"{DEMO_ALERT_MARKER} Application server disk usage exceeded 80%.",
        f"{DEMO_ALERT_MARKER} Edge switch port errors elevated.",
        "Operator-maintained alert; not demo data.",
    ]
    assert {alert["id"] for alert in analytics["latest_alerts"]} == {
        demo_alert_id("core-router-packet-loss"),
        demo_alert_id("app-server-disk-usage"),
        demo_alert_id("edge-switch-port-errors"),
        "existing-operator-alert",
    }

    assert cleanup_demo_alerts(database_engine) == 4
    assert cleanup_demo_alerts(database_engine) == 0

    with session_factory() as session:
        remaining_alerts = session.scalars(select(Alert)).all()
        device_rows_after = [
            (device.id, device.name, device.ip_address, device.device_type, device.status)
            for device in session.scalars(select(Device).order_by(Device.id)).all()
        ]

    assert [(alert.id, alert.message) for alert in remaining_alerts] == [
        ("existing-operator-alert", "Operator-maintained alert; not demo data.")
    ]
    assert device_rows_after == device_rows_before
    assert client.get("/analytics/devices").json()["total_alerts"] == 1