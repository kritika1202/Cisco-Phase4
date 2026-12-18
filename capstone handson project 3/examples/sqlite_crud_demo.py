from pathlib import Path
from tempfile import TemporaryDirectory

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db.database import Base
from app.db.models import DeviceRow


def main() -> None:
    with TemporaryDirectory() as directory:
        engine = create_engine(f"sqlite:///{Path(directory) / 'demo.db'}")
        try:
            Base.metadata.create_all(engine)
            with Session(engine) as session:
                session.add(DeviceRow(
                    device_id="DEMO-1", name="Demo", device_type="router",
                    ip_address="192.0.2.1", status="online",
                ))
                session.commit()
                print("Create: added DEMO-1")

                device = session.scalar(select(DeviceRow).where(DeviceRow.device_id == "DEMO-1"))
                if device is None:
                    raise RuntimeError("Demo device was not saved")
                print(f"Read: {device.device_id}, {device.status}")

                device.status = "offline"
                session.commit()
                print(f"Update: {device.device_id}, {device.status}")

                session.delete(device)
                session.commit()
                print("Delete: removed DEMO-1")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
