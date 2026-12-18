from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.repositories.analytics import device_analytics


class TypeCount(BaseModel):
    device_type: str
    online: int
    offline: int


class AlertCount(BaseModel):
    device_id: str
    device_name: str
    alert_count: int


class LatestAlert(BaseModel):
    id: int
    device_id: str
    device_name: str
    message: str
    timestamp: datetime


class AnalyticsResponse(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    by_type: list[TypeCount]
    total_alerts: int
    alert_counts: list[AlertCount]
    repeated_alert_devices: list[AlertCount]
    latest_alerts: list[LatestAlert]


router = APIRouter()


@router.get("/analytics/devices", response_model=AnalyticsResponse)
def analytics(session: Annotated[Session, Depends(get_session, scope="function")]) -> dict:
    return device_analytics(session)
