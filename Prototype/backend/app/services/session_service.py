from sqlalchemy.orm import Session
from sqlalchemy import and_, text
from app.models.session import AttendanceSession
from app.models.attendance import AttendanceRecord
from datetime import date, datetime, timedelta
from uuid import UUID
from fastapi import HTTPException


def _get_section_by_name(db: Session, section_name: str):
    row = db.execute(
        text(
            """
            SELECT s.id, 
                   CONCAT(d.code, '-', s.section_code, '-', s.year_of_study) as section_name
            FROM sections s
            JOIN departments d ON s.department_id = d.id
            WHERE CONCAT(d.code, '-', s.section_code, '-', s.year_of_study) = :section_name
            """
        ),
        {"section_name": section_name},
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail=f"Section not found: {section_name}")
    return row


def _get_student_section_id(db: Session, student_id: UUID):
    row = db.execute(
        text(
            """
            SELECT section_id
            FROM student_profiles
            WHERE user_id = :student_id
            """
        ),
        {"student_id": student_id},
    ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Student profile not found")
    return row.section_id


def get_session_label(db: Session, session: AttendanceSession) -> str:
    if session.section_id:
        row = db.execute(
            text(
                """
                SELECT CONCAT(d.code, '-', s.section_code, '-', s.year_of_study) as section_name
                FROM sections s
                JOIN departments d ON s.department_id = d.id
                WHERE s.id = :section_id
                """
            ),
            {"section_id": session.section_id},
        ).fetchone()
        if row:
            return row.section_name
    return "Unknown Section"

def start_session(db: Session, faculty_id: UUID, class_name: str, period_hour: int):
    session_date = date.today()
    section = _get_section_by_name(db, class_name)
    
    # Check for existing active session
    existing = db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.section_id == section.id,
            AttendanceSession.session_date == session_date,
            AttendanceSession.period_hour == period_hour,
            AttendanceSession.is_active == True
        )
    ).first()
    
    if existing:
        raise HTTPException(status_code=400, detail="Session already exists for this period")
    
    # Create new session
    new_session = AttendanceSession(
        faculty_id=faculty_id,
        section_id=section.id,
        period_hour=period_hour,
        session_date=session_date,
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

def get_active_session(db: Session, user_id: UUID = None, user_role: str = None, session_date: date = None, period_hour: int = None):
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

    if user_role == "student" and user_id:
        query = query.filter(AttendanceSession.section_id == _get_student_section_id(db, user_id))
    elif user_role == "faculty" and user_id:
        query = query.filter(AttendanceSession.faculty_id == user_id)
    
    return query.first()

def get_all_active_sessions(db: Session, session_date: date = None):
    if session_date is None:
        session_date = date.today()
    
    return db.query(AttendanceSession).filter(
        and_(
            AttendanceSession.session_date == session_date,
            AttendanceSession.is_active == True
        )
    ).all()

def validate_session_active(db: Session, session_id: UUID):
    session = db.query(AttendanceSession).filter(AttendanceSession.id == session_id).first()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not session.is_active:
        raise HTTPException(status_code=400, detail="Session is not active")
    
    return session
