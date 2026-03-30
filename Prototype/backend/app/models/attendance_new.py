# app/models/attendance_new.py
from sqlalchemy import Column, Integer, String, ForeignKey, DateTime, UniqueConstraint, text
from .base import Base

class Attendance(Base):
    __tablename__ = 'attendance'
    
    attendance_id = Column(Integer, primary_key=True, autoincrement=True)
    roll_no = Column(String(20), ForeignKey('students.roll_no'), nullable=False)
    session_id = Column(Integer, ForeignKey('active_sessions.session_id'), nullable=False)
    marked_at = Column(DateTime, nullable=False, server_default=text('NOW()'))
    
    __table_args__ = (
        UniqueConstraint('roll_no', 'session_id', name='unique_attendance'),
    )
