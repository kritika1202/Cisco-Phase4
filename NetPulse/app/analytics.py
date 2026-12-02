from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from app.models import Alert, Device


DEVICE_TYPES = ("router", "switch", "server")


def get_device_analytics(db: Session) -> dict:
    supported_device_state = or_(
        and_(Device.status == "online", Device.device_type.in_(DEVICE_TYPES)),
        and_(Device.status == "offline", Device.device_type.in_(DEVICE_TYPES)),
    )
    totals = (
        db.query(
            func.count(Device.id).label("total_devices"),
            func.coalesce(
                func.sum(case((Device.status == "online", 1), else_=0)), 0
            ).label("online_devices"),
            func.coalesce(
                func.sum(case((Device.status == "offline", 1), else_=0)), 0
            ).label("offline_devices"),
        )
        .filter(supported_device_state)
        .one()
    )

    grouped_counts = (
        db.query(
            Device.device_type.label("device_type"),
            Device.status.label("status"),
            func.count(Device.id).label("count"),
        )
        .filter(supported_device_state)
        .group_by(Device.device_type, Device.status)
        .order_by(Device.device_type, Device.status)
        .all()
    )

    alert_counts = (
        db.query(
            Device.id.label("device_id"),
            Device.name.label("device_name"),
            func.count(Alert.id).label("alert_count"),
        )
        .outerjoin(Alert, Alert.device_id == Device.id)
        .group_by(Device.id, Device.name)
        .order_by(Device.id)
        .all()
    )

    repeated_alerts = (
        db.query(
            Device.id.label("device_id"),
            Device.name.label("device_name"),
            func.count(Alert.id).label("alert_count"),
        )
        .join(Alert, Alert.device_id == Device.id)
        .group_by(Device.id, Device.name)
        .having(func.count(Alert.id) > 1)
        .order_by(func.count(Alert.id).desc(), Device.id)
        .all()
    )

    latest_alert_subquery = (
        select(
            Alert.id.label("id"),
            Alert.device_id.label("device_id"),
            Alert.message.label("message"),
            Alert.created_at.label("created_at"),
            func.row_number()
            .over(
                partition_by=Alert.device_id,
                order_by=(Alert.created_at.desc(), Alert.id.desc()),
            )
            .label("alert_rank"),
        )
        .subquery("latest_alerts")
    )
    latest_alerts = (
        db.query(
            latest_alert_subquery.c.id,
            latest_alert_subquery.c.device_id,
            Device.name.label("device_name"),
            latest_alert_subquery.c.message,
            latest_alert_subquery.c.created_at,
        )
        .join(Device, Device.id == latest_alert_subquery.c.device_id)
        .filter(latest_alert_subquery.c.alert_rank == 1)
        .order_by(latest_alert_subquery.c.created_at.desc(), latest_alert_subquery.c.id.desc())
        .all()
    )

    return {
        "total_devices": totals.total_devices,
        "online_devices": totals.online_devices,
        "offline_devices": totals.offline_devices,
        "device_counts_by_type_and_status": grouped_counts,
        "total_alerts": db.query(func.count(Alert.id)).scalar() or 0,
        "alert_counts_per_device": alert_counts,
        "devices_with_repeated_alerts": repeated_alerts,
        "latest_alerts": latest_alerts,
    }