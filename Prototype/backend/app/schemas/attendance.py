from pydantic import BaseModel
from typing import List
import uuid
from datetime import date, datetime

from app.models.attendance import AttendanceStatus

class AttendanceRecordBase(BaseModel):
    student_id: uuid.UUID
    attendance_date: date
    period_hour: int
    status: AttendanceStatus = AttendanceStatus.present

class AttendanceRecord(AttendanceRecordBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True
