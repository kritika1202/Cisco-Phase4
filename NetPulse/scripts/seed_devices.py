from sqlalchemy import Engine, select
from sqlalchemy.orm import sessionmaker

from app.database import Base, engine
from app.models import Device


DEMO_DEVICES = (
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
)


def seed_devices(database_engine: Engine = engine) -> tuple[int, int]:
    Base.metadata.create_all(bind=database_engine)
    session_factory = sessionmaker(autoflush=False, bind=database_engine)
    inserted = 0
    skipped = 0
    with session_factory() as session:
        for name, device_type, ip_address, status in DEMO_DEVICES:
            existing_id = session.scalar(
                select(Device.id).where(Device.ip_address == ip_address)
            )
            if existing_id is not None:
                skipped += 1
                continue
            session.add(
                Device(
                    name=name,
                    device_type=device_type,
                    ip_address=ip_address,
                    status=status,
                )
            )
            inserted += 1
        session.commit()
    return inserted, skipped


if __name__ == "__main__":
    inserted, skipped = seed_devices()
    print(f"Seed complete: {inserted} inserted, {skipped} skipped.")