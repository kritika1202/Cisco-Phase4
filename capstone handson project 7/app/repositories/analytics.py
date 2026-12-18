from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.db.models import AlertRow, DeviceRow


def device_analytics(session: Session) -> dict:
    totals = session.execute(select(
        func.count(DeviceRow.device_id),
        func.count(case((DeviceRow.status == "online", 1))),
        func.count(case((DeviceRow.status == "offline", 1))),
    )).one()
    grouped = session.execute(
        select(DeviceRow.device_type, DeviceRow.status, func.count(DeviceRow.device_id))
        .where(and_(or_(DeviceRow.status == "online", DeviceRow.status == "offline"),
                    DeviceRow.device_type.is_not(None)))
        .group_by(DeviceRow.device_type, DeviceRow.status)
        .order_by(DeviceRow.device_type, DeviceRow.status)
    ).all()
    distribution = {kind: {"device_type": kind, "online": 0, "offline": 0}
                    for kind in ("router", "switch", "server")}
    for kind, status, count in grouped:
        distribution.setdefault(kind, {"device_type": kind, "online": 0, "offline": 0})[status] = count

    counts = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .outerjoin(AlertRow, DeviceRow.device_id == AlertRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .order_by(DeviceRow.device_id)
    ).all()
    repeated = session.execute(
        select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
        .join(AlertRow, DeviceRow.device_id == AlertRow.device_id)
        .group_by(DeviceRow.device_id, DeviceRow.name)
        .having(func.count(AlertRow.id) > 1)
        .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
    ).all()
    latest = select(
        AlertRow.id.label("id"), AlertRow.device_id.label("device_id"),
        AlertRow.message.label("message"), AlertRow.timestamp.label("timestamp"),
        func.row_number().over(
            partition_by=AlertRow.device_id,
            order_by=(AlertRow.timestamp.desc(), AlertRow.id.desc()),
        ).label("position"),
    ).subquery()
    latest_rows = session.execute(
        select(latest.c.id, latest.c.device_id, DeviceRow.name, latest.c.message, latest.c.timestamp)
        .join(DeviceRow, DeviceRow.device_id == latest.c.device_id)
        .where(latest.c.position == 1)
        .order_by(latest.c.timestamp.desc(), latest.c.id.desc())
        .limit(10)
    ).all()

    def counts_as_dict(rows):
        return [{"device_id": row.device_id, "device_name": row.name,
                 "alert_count": row.alert_count} for row in rows]

    return {
        "total_devices": totals[0], "online_devices": totals[1], "offline_devices": totals[2],
        "by_type": list(distribution.values()),
        "total_alerts": session.scalar(select(func.count(AlertRow.id))),
        "alert_counts": counts_as_dict(counts),
        "repeated_alert_devices": counts_as_dict(repeated),
        "latest_alerts": [
            {"id": row.id, "device_id": row.device_id, "device_name": row.name,
             "message": row.message, "timestamp": row.timestamp}
            for row in latest_rows
        ],
    }
