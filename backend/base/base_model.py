from sqlalchemy import Column, DateTime, Boolean
from sqlalchemy.sql import func
from datetime import datetime, timezone, timedelta

_IST = timezone(timedelta(hours=5, minutes=30))

def _now_ist():
    return datetime.now(_IST).replace(tzinfo=None)


class BaseModel:
    created_at = Column(DateTime(timezone=False), default=_now_ist, nullable=False)
    updated_at = Column(DateTime(timezone=False), default=_now_ist, onupdate=_now_ist, nullable=False)
    is_deleted = Column(Boolean, default=False, nullable=False)
