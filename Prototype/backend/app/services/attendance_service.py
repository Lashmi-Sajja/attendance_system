from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import date, datetime
import uuid
import os
from fastapi import HTTPException 

from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.services.user_service import verify_face_embedding_1_to_1
from app.services import session_service


def get_current_period_hour() -> int:
    """
    Returns the current period hour based on time.
    9-10: 9, 10-11: 10, 11-12: 11, 1-2: 13, 2-3: 14, 3-4: 15
    """
    now = datetime.now()
    hour = now.hour
    
    if 9 <= hour < 12:
        return hour
    elif 13 <= hour < 16:
        return hour
    else:
        raise ValueError("No active class period at this time")

def verify_student_identity_and_mark_attendance(
    db: Session, student_id: uuid.UUID, session_id: uuid.UUID = None
) -> AttendanceRecord:
    """
    Marks attendance for authenticated student.
    Student identity already verified via JWT token during login.
    """
    if not session_id:
        raise HTTPException(status_code=400, detail="A session ID is required to mark attendance.")

    # Validate the session and get its details
    session = session_service.validate_session_active(db, session_id)
    student_section = db.execute(
        text(
            """
            SELECT section_id
            FROM student_profiles
            WHERE user_id = :student_id
            """
        ),
        {"student_id": student_id},
    ).fetchone()
    if not student_section:
        raise ValueError("Student profile not found.")
    if session.section_id and student_section.section_id != session.section_id:
        raise ValueError("This session is not for the student's section.")
    
    today = date.today()
    # Use the period hour from the session, not the current time
    period_hour = session.period_hour
    
    existing_record = db.query(AttendanceRecord).filter(
        AttendanceRecord.student_id == student_id,
        AttendanceRecord.attendance_date == today,
        AttendanceRecord.period_hour == period_hour
    ).first()

    if existing_record:
        raise ValueError(f"Attendance already marked for {period_hour}:00-{period_hour+1}:00 hour.")

    new_attendance_record = AttendanceRecord(
        student_id=student_id,
        attendance_date=today,
        period_hour=period_hour,
        status=AttendanceStatus.present,
        session_id=session_id
    )
    db.add(new_attendance_record)
    db.commit()
    db.refresh(new_attendance_record)

    return new_attendance_record

def get_student_attendance_history(db: Session, student_id: uuid.UUID) -> List[AttendanceRecord]:
    """
    Retrieves all attendance records for a given student.
    """
    return db.query(AttendanceRecord).filter(
        AttendanceRecord.student_id == student_id
    ).order_by(AttendanceRecord.attendance_date.desc(), AttendanceRecord.period_hour).all()

def get_all_attendance_for_date(db: Session, attendance_date: date) -> List[AttendanceRecord]:
    """
    Retrieves all attendance records for a given date.
    """
    return db.query(AttendanceRecord).filter(
        AttendanceRecord.attendance_date == attendance_date
    ).order_by(AttendanceRecord.period_hour, AttendanceRecord.created_at).all()
