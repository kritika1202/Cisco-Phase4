"""Populate the demo inventory without changing existing devices."""

from sqlalchemy import or_, select

from app.db.database import Base, SessionLocal, engine
from app.db.models import DeviceRow


DEVICES = [
    ("demo-router-01", "Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("demo-router-02", "Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("demo-router-03", "Office-Router-03", "router", "192.168.60.13", "online"),
    ("demo-router-04", "Edge-Router-04", "router", "192.168.60.14", "online"),
    ("demo-router-05", "Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("demo-switch-01", "Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("demo-switch-02", "Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("demo-switch-03", "Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("demo-switch-04", "Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("demo-switch-05", "Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("demo-server-01", "App-Server-01", "server", "172.16.60.31", "online"),
    ("demo-server-02", "Database-Server-02", "server", "172.16.60.32", "online"),
    ("demo-server-03", "Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("demo-server-04", "File-Server-04", "server", "172.16.60.34", "online"),
    ("demo-server-05", "Monitoring-Server-05", "server", "172.16.60.35", "online"),
]


def seed() -> tuple[int, int]:
    Base.metadata.create_all(engine)
    inserted = skipped = 0
    with SessionLocal.begin() as session:
        for device_id, name, device_type, ip_address, status in DEVICES:
            existing = session.scalar(select(DeviceRow).where(or_(
                DeviceRow.device_id == device_id,
                DeviceRow.name == name,
                DeviceRow.ip_address == ip_address,
            )))
            if existing is not None:
                skipped += 1
                continue
            session.add(DeviceRow(device_id=device_id, name=name, device_type=device_type,
                                  ip_address=ip_address, status=status))
            inserted += 1
    return inserted, skipped


if __name__ == "__main__":
    inserted, skipped = seed()
    print(f"Inserted: {inserted}; skipped: {skipped}")
