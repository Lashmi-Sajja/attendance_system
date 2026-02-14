from typing import List
from sqlalchemy.orm import Session
from datetime import date, datetime
import uuid
import os
from fastapi import HTTPException # Import HTTPException

from app.models.attendance import AttendanceRecord, AttendanceStatus
from app.services.user_service import verify_face_embedding_1_to_1
from app.services import session_service # Import session_service

def get_current_period_hour() -> int:
    """
    Returns the current period hour based on time.
    9-10: 9, 10-11: 10, 11-12: 11, 1-2: 13, 2-3: 14, 3-4: 15
    
    For testing: Set TEST_HOUR environment variable to override
    """
    # Check for test override
    test_hour = os.getenv('TEST_HOUR')
    if test_hour:
        hour = int(test_hour)
        if hour in [9, 10, 11, 13, 14, 15]:
            return hour
        else:
            raise ValueError(f"TEST_HOUR must be one of: 9, 10, 11, 13, 14, 15")
    
    now = datetime.now()
    hour = now.hour
    
    if 9 <= hour < 12:
        return hour
    elif 13 <= hour < 16:
        return hour
    else:
        raise ValueError("No active class period at this time")

def verify_student_identity_and_mark_attendance(
    db: Session, student_id: uuid.UUID, live_embedding: List[float], session_id: uuid.UUID = None
) -> AttendanceRecord:
    """
    Verifies student identity and marks attendance for current hour.
    Raises ValueError if identity verification fails or attendance is already marked.
    """
    is_student_verified = verify_face_embedding_1_to_1(db, student_id, live_embedding)

    if not is_student_verified:
        raise ValueError("Student identity verification failed.")

    today = date.today()
    
    if session_id:
        try:
            active_session = session_service.validate_session_active(db, session_id)
            period_hour = active_session.period_hour
        except HTTPException as e:
            # Re-raise session-related HTTPExceptions as ValueErrors for 409 Conflict
            # This aligns with the existing error handling for this endpoint
            raise ValueError(e.detail)
    else:
        period_hour = get_current_period_hour()
    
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

