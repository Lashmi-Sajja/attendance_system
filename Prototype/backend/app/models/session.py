from sqlalchemy import Column, UUID, Text, SmallInteger, Date, TIMESTAMP, Boolean, ForeignKey, CheckConstraint, UniqueConstraint
from sqlalchemy.sql import func
from app.models.base import Base
import uuid

class AttendanceSession(Base):
    __tablename__ = "attendance_sessions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    faculty_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    class_name = Column(Text, nullable=False)
    period_hour = Column(SmallInteger, nullable=False)
    session_date = Column(Date, nullable=False)
    started_at = Column(TIMESTAMP(timezone=True), server_default=func.now())
    expected_end_time = Column(TIMESTAMP(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True)
    ended_at = Column(TIMESTAMP(timezone=True), nullable=True)
    
    __table_args__ = (
        CheckConstraint('period_hour IN (9, 10, 11, 13, 14, 15)', name='valid_period_hour'),
        UniqueConstraint('faculty_id', 'session_date', 'period_hour', name='unique_session'),
    )
