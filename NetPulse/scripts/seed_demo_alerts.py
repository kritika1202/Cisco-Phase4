import argparse
from datetime import datetime, timezone
from uuid import UUID, uuid5

from sqlalchemy import delete, inspect, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.database import engine
from app.models import Alert, Device


DEMO_ALERT_MARKER = "[DEMO:CAPSTONE7]"
DEMO_NAMESPACE = UUID("1a665f15-9e03-40d2-8d94-9f359f693d13")
DEMO_ALERTS = (
    (
        "core-router-cpu",
        "192.168.60.11",
        f"{DEMO_ALERT_MARKER} Core router CPU utilization exceeded 85%.",
        datetime(2026, 12, 2, 8, 30, tzinfo=timezone.utc),
    ),
    (
        "core-router-packet-loss",
        "192.168.60.11",
        f"{DEMO_ALERT_MARKER} Core router packet loss detected.",
        datetime(2026, 12, 2, 11, 15, tzinfo=timezone.utc),
    ),
    (
        "edge-switch-port-errors",
        "10.20.60.21",
        f"{DEMO_ALERT_MARKER} Edge switch port errors elevated.",
        datetime(2026, 12, 2, 9, 45, tzinfo=timezone.utc),
    ),
    (
        "app-server-disk-usage",
        "172.16.60.31",
        f"{DEMO_ALERT_MARKER} Application server disk usage exceeded 80%.",
        datetime(2026, 12, 2, 10, 20, tzinfo=timezone.utc),
    ),
)


def demo_alert_id(key: str) -> str:
    return str(uuid5(DEMO_NAMESPACE, key))


DEMO_ALERT_IDS = tuple(demo_alert_id(alert[0]) for alert in DEMO_ALERTS)


def ensure_alert_schema(database_engine: Engine) -> None:
    tables = set(inspect(database_engine).get_table_names())
    missing = {"devices", "alerts"} - tables
    if missing:
        raise RuntimeError(f"Database is missing required tables: {', '.join(sorted(missing))}")


def seed_demo_alerts(database_engine: Engine = engine) -> tuple[int, int]:
    ensure_alert_schema(database_engine)
    session_factory = sessionmaker(autoflush=False, bind=database_engine)
    inserted = 0
    skipped = 0

    with session_factory() as session:
        device_ids = {
            device.ip_address: device.id
            for device in session.scalars(
                select(Device).where(Device.ip_address.in_({alert[1] for alert in DEMO_ALERTS}))
            ).all()
        }
        missing_ips = {alert[1] for alert in DEMO_ALERTS} - device_ids.keys()
        if missing_ips:
            raise RuntimeError(f"Cannot seed demo alerts; devices are missing IPs: {', '.join(sorted(missing_ips))}")

        for key, ip_address, message, created_at in DEMO_ALERTS:
            alert_id = demo_alert_id(key)
            existing = session.get(Alert, alert_id)
            if existing is not None:
                skipped += 1
                continue
            session.add(
                Alert(
                    id=alert_id,
                    device_id=device_ids[ip_address],
                    message=message,
                    created_at=created_at,
                )
            )
            inserted += 1

        session.commit()
    return inserted, skipped


def cleanup_demo_alerts(database_engine: Engine = engine) -> int:
    ensure_alert_schema(database_engine)
    session_factory = sessionmaker(autoflush=False, bind=database_engine)
    with session_factory() as session:
        result = session.execute(
            delete(Alert).where(
                Alert.id.in_(DEMO_ALERT_IDS),
                Alert.message.startswith(DEMO_ALERT_MARKER),
            )
        )
        session.commit()
        return result.rowcount or 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed or remove only the NetPulse Capstone 7 demo alerts.")
    parser.add_argument("action", choices=("seed", "cleanup"), nargs="?", default="seed")
    action = parser.parse_args().action

    if action == "seed":
        inserted, skipped = seed_demo_alerts()
        print(f"Demo alerts: {inserted} inserted, {skipped} skipped.")
        for (key, _, _, _), alert_id in zip(DEMO_ALERTS, DEMO_ALERT_IDS):
            print(f"{key}: {alert_id}")
    else:
        removed = cleanup_demo_alerts()
        print(f"Demo alerts removed: {removed}.")


if __name__ == "__main__":
    main()