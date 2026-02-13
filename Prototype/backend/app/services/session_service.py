from sqlalchemy.orm import Session
from sqlalchemy import and_
from app.models.session import AttendanceSession
from app.models.attendance import AttendanceRecord
from datetime import date, datetime, timedelta
from uuid import UUID
from fastapi import HTTPException

def start_session(db: Session, faculty_id: UUID, class_name: str, period_hour: int):
    session_date = date.today()
    
    # Check for existing active session
    existing = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.faculty_id == faculty_id,
            AttendanceSession.session_date == session_date,
            AttendanceSession.period_hour == period_hour
        )
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Session already exists for this period")
    
    # Calculate expected end time (period_hour + 1)
    # This creates a timezone-aware datetime object based on the server's local timezone
    end_hour = period_hour + 1
    naive_end_time = datetime.combine(session_date, datetime.min.time()).replace(hour=end_hour)
    local_tz = datetime.now().astimezone().tzinfo
    expected_end_time = naive_end_time.replace(tzinfo=local_tz)

    # Create new session
    new_session = AttendanceSession(
        faculty_id=faculty_id,
        class_name=class_name,
        period_hour=period_hour,
        session_date=session_date,
        expected_end_time=expected_end_time,
        is_active=True
    )
    db.add(new_session)
    db.commit()
    db.refresh(new_session)
    return new_session

def end_session(db: Session, session_id: UUID, faculty_id: UUID):
    session = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.faculty_id != faculty_id:
        raise HTTPException(status_code=403, detail="Not authorized to end this session")
    
    if not session.is_active:
        raise HTTPException(status_code=400, detail="Session already ended")
    
    # Count students present
    count = db.query(AttendanceRecord).filter(AttendanceRecord.session_id == session_id).count()
    
    # End session
    session.is_active = False
    session.ended_at = datetime.now()
    db.commit()
    
    return count

def get_active_session(db: Session, session_date: date = None, period_hour: int = None):
    if session_date is None:
        session_date = date.today()
    
    query = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.session_date == session_date,
            AttendanceSession.is_active == True
        )
    )
    
    if period_hour:
        query = query.filter(AttendanceSession.period_hour == period_hour)
    
    return query.first()

def validate_session_active(db: Session, session_id: UUID):
    session = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not session.is_active:
        raise HTTPException(status_code=400, detail="Session is not active")
    
    return session
