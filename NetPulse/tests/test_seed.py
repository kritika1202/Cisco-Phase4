from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Device
from scripts.seed_devices import DEMO_DEVICES, seed_devices


def test_seeding_is_idempotent_and_preserves_existing_rows(tmp_path):
    database_engine = create_engine(
        f"sqlite:///{tmp_path / 'seed-test.db'}",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=database_engine)
    session_factory = sessionmaker(bind=database_engine)
    existing_ip = DEMO_DEVICES[0][2]
    with session_factory() as session:
        session.add(
            Device(
                name="Keep-Existing-Name",
                device_type="router",
                ip_address=existing_ip,
                status="offline",
            )
        )
        session.add(
            Device(
                name="Unrelated-Device",
                device_type="server",
                ip_address="203.0.113.99",
                status="online",
            )
        )
        session.commit()

    assert seed_devices(database_engine) == (len(DEMO_DEVICES) - 1, 1)
    assert seed_devices(database_engine) == (0, len(DEMO_DEVICES))

    with session_factory() as session:
        rows = session.scalars(select(Device)).all()
        preserved = session.scalar(select(Device).where(Device.ip_address == existing_ip))

    assert len(rows) == len(DEMO_DEVICES) + 1
    assert preserved.name == "Keep-Existing-Name"
    assert preserved.status == "offline"
    database_engine.dispose()