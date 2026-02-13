import enum
from sqlalchemy import Column, ForeignKey, Integer, Enum, Date, DateTime, text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base

class AttendanceStatus(enum.Enum):
    present = "present"
    absent = "absent"

class AttendanceRecord(Base):
    __tablename__ = 'attendance_records'
    id = Column(Integer, primary_key=True, autoincrement=True)
    student_id = Column(UUID(as_uuid=True), ForeignKey('users.id'), nullable=False)
    attendance_date = Column(Date, nullable=False)
    period_hour = Column(Integer, nullable=False)  # 9, 10, 11, 13, 14, 15
    status = Column(Enum(AttendanceStatus), nullable=False, server_default=text("'present'"))
    session_id = Column(UUID(as_uuid=True), ForeignKey('attendance_sessions.id'), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=text("now()"))
    
    __table_args__ = (
        UniqueConstraint('student_id', 'attendance_date', 'period_hour', name='unique_student_date_hour'),
    )
