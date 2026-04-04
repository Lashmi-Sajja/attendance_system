# app/api/endpoints/attendance_v2.py
"""Attendance endpoints using new schema"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File, Form
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)
from typing import Optional
from datetime import date

from app.database import get_db
from app.core.security import get_current_user
from app.middleware.rate_limiter import rate_limiter
from app.services import attendance_service_new, session_service_new, faculty_service, face_service

router = APIRouter()

@router.post("/mark")
async def mark_attendance(
    request: Request,
    session_id: int = Form(...),
    image: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Mark attendance for student (requires faculty face verification)"""
    # Rate limit
    await rate_limiter.check_rate_limit(request, max_requests=20)

    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can mark attendance"
        )

    if image.content_type not in ("image/jpeg", "image/png"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image must be JPEG or PNG"
        )

    image_bytes = await image.read()

    try:
        embedding = face_service.extract_embedding(image_bytes)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    # Verify session exists and retrieve its faculty
    session_faculty_id = session_service_new.get_session_faculty(db, session_id)

    if not session_faculty_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found"
        )

    # Verify student belongs to the session's class
    session_class_id = session_service_new.get_session_class_id(db, session_id)
    if int(current_user.get("class_id")) != session_class_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not enrolled in the class for this session"
        )

    # Verify faculty face
    is_verified = faculty_service.verify_faculty_face(db, session_faculty_id, embedding)

    if not is_verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Faculty face verification failed"
        )

    # Mark attendance
    try:
        roll_no = current_user.get("sub")
        attendance = attendance_service_new.mark_attendance(db, roll_no, session_id)
        logger.info("attendance_marked", extra={"roll_no": roll_no, "session_id": session_id})
        return {
            "message": "Attendance marked successfully",
            "attendance_id": attendance["attendance_id"],
            "marked_at": str(attendance["marked_at"])
        }
    except ValueError as e:
        logger.warning("attendance_duplicate", extra={"roll_no": current_user.get("sub"), "session_id": session_id})
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )

@router.get("/session/{session_id}")
async def get_session_attendance(
    session_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get attendance for a session (faculty only)"""
    if current_user.get("role") not in ("faculty", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty can view session attendance"
        )

    records = attendance_service_new.get_session_attendance(db, session_id)

    return {
        "session_id": session_id,
        "total_present": len(records),
        "records": records
    }

@router.get("/percentage")
async def get_attendance_percentage(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Per-subject attendance percentage for the logged-in student.
    Returns attended / total_sessions for each subject, with at_risk flag (< 75%).
    """
    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can view their attendance percentage"
        )

    roll_no = current_user.get("sub")
    percentages = attendance_service_new.get_attendance_percentage(db, roll_no)

    return {"roll_no": roll_no, "subjects": percentages}


@router.get("/student")
async def get_student_attendance(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get attendance records for current student"""
    if current_user.get("role") != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can view their attendance"
        )

    roll_no = current_user.get("sub")
    records = attendance_service_new.get_student_attendance(db, roll_no, start_date, end_date)

    return {
        "roll_no": roll_no,
        "total_records": len(records),
        "records": records
    }
