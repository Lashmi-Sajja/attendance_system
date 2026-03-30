# app/models/active_session.py
from sqlalchemy import Column, Integer, Date, DateTime, Boolean, ForeignKey, UniqueConstraint, text
from .base import Base

class ActiveSession(Base):
    __tablename__ = 'active_sessions'
    
    session_id = Column(Integer, primary_key=True, autoincrement=True)
    assign_id = Column(Integer, ForeignKey('faculty_assignments.assign_id'), nullable=False)
    session_date = Column(Date, nullable=False, server_default=text('CURRENT_DATE'))
    started_at = Column(DateTime, nullable=False, server_default=text('NOW()'))
    ended_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    
    __table_args__ = (
        UniqueConstraint('assign_id', 'session_date', name='unique_active_session'),
    )
