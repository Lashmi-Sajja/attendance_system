from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel
from datetime import date
from uuid import UUID

from app.database import get_db
from app.core.security import get_current_user
from app.models.user import User as DBUser
from app.schemas.user import User as UserSchema
from app.services import user_service, attendance_service, session_service
from app.middleware.rate_limiter import rate_limiter

router = APIRouter()

class FaceVerificationRequest(BaseModel):
    live_embedding: List[float]
    session_id: Optional[UUID] = None

@router.post("/verify-faculty", status_code=status.HTTP_200_OK)
async def verify_faculty(
    request: Request,
    request_body: FaceVerificationRequest,
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Rate limit: 20 attendance attempts per minute
    await rate_limiter.check_rate_limit(request, max_requests=20)
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can initiate faculty verification."
        )

    live_embedding = request_body.live_embedding

    if not live_embedding or len(live_embedding) != 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid face embedding provided."
        )
    
    # Validate session if provided
    session = None
    if request_body.session_id:
        session = session_service.validate_session_active(db, request_body.session_id)
        # Verify against session's faculty
        is_verified = user_service.verify_face_embedding_1_to_1(db, session.faculty_id, live_embedding)
        if not is_verified:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Faculty verification failed for this session."
            )
        faculty_user = db.query(DBUser).filter(DBUser.id == session.faculty_id).first()
    else:
        # Identify which faculty member is scanning (1-to-N matching)
        faculty_user = user_service.identify_faculty_by_face_embedding(db, live_embedding)
        
        if not faculty_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Faculty not recognized."
            )

    # Mark attendance for the logged-in student (already verified during login)
    try:
        attendance_record = attendance_service.verify_student_identity_and_mark_attendance(
            db, current_user.id, request_body.session_id
        )
        return {
            "message": "Attendance marked successfully!",
            "faculty_name": faculty_user.full_name,
            "student_name": current_user.full_name,
            "attendance_date": attendance_record.attendance_date,
            "period": f"{attendance_record.period_hour}:00-{attendance_record.period_hour+1}:00",
            "status": attendance_record.status.value
        }
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.post("/verify-student", status_code=status.HTTP_201_CREATED)
async def verify_student(
    request: Request,
    request_body: FaceVerificationRequest,
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Rate limit: 20 attendance attempts per minute
    await rate_limiter.check_rate_limit(request, max_requests=20)
    
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can mark their attendance."
        )

    live_embedding = request_body.live_embedding

    if not live_embedding or len(live_embedding) != 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid face embedding provided."
        )

    # Validate session if provided
    if request_body.session_id:
        try:
            session_service.validate_session_active(db, request_body.session_id)
        except HTTPException as e:
            raise e # Re-raise the HTTPException from session_service

    try:
        attendance_record = attendance_service.verify_student_identity_and_mark_attendance(
            db, current_user.id, request_body.session_id
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    period_start = attendance_record.period_hour
    period_end = period_start + 1
    
    return {
        "message": "Attendance marked successfully!",
        "student_name": current_user.full_name,
        "attendance_date": attendance_record.attendance_date,
        "period": f"{period_start}:00-{period_end}:00",
        "status": attendance_record.status.value
    }

@router.get("/student/me", status_code=status.HTTP_200_OK)
async def get_my_attendance_history(
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "student":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can view their own attendance history."
        )
    
    attendance_history = attendance_service.get_student_attendance_history(db, current_user.id)
    
    return {
        "student_name": current_user.full_name,
        "records": [
            {
                "date": record.attendance_date,
                "period": f"{record.period_hour}:00-{record.period_hour+1}:00",
                "status": record.status.value,
                "created_at": record.created_at
            }
            for record in attendance_history
        ]
    }

@router.get("/faculty/view", status_code=status.HTTP_200_OK)
async def get_attendance_for_date(
    attendance_date: date = Query(..., description="Date of the attendance (YYYY-MM-DD)"),
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "faculty":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty members can view attendance."
        )
    
    attendance_records = attendance_service.get_all_attendance_for_date(db, attendance_date)
    
    # Get student names
    student_ids = [record.student_id for record in attendance_records]
    students = db.query(DBUser).filter(DBUser.id.in_(student_ids)).all()
    student_map = {student.id: student.full_name for student in students}
    
    return {
        "date": attendance_date,
        "total_present": len(attendance_records),
        "records": [
            {
                "student_name": student_map.get(record.student_id, "Unknown"),
                "period": f"{record.period_hour}:00-{record.period_hour+1}:00",
                "status": record.status.value,
                "marked_at": record.created_at
            }
            for record in attendance_records
        ]
    }

@router.get("/students", status_code=status.HTTP_200_OK)
async def get_all_students(
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "faculty":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty members can view student list."
        )
    
    students = db.query(DBUser).filter(DBUser.role == "student").order_by(DBUser.full_name).all()
    
    return {
        "students": [
            {
                "id": str(student.id),
                "name": student.full_name
            }
            for student in students
        ]
    }

@router.post("/manual-mark", status_code=status.HTTP_201_CREATED)
async def manual_mark_attendance(
    student_id: str = Query(...),
    attendance_date: date = Query(...),
    period_hour: int = Query(...),
    current_user: UserSchema = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "faculty":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty members can manually mark attendance."
        )
    
    # Check if already marked
    from app.models.attendance import AttendanceRecord, AttendanceStatus
    import uuid
    
    student_uuid = uuid.UUID(student_id)
    
    existing = db.query(AttendanceRecord).filter(
        AttendanceRecord.student_id == student_uuid,
        AttendanceRecord.attendance_date == attendance_date,
        AttendanceRecord.period_hour == period_hour
    ).first()
    
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendance already marked for this period.")
    
    new_record = AttendanceRecord(
        student_id=student_uuid,
        attendance_date=attendance_date,
        period_hour=period_hour,
        status=AttendanceStatus.present
    )
    db.add(new_record)
    db.commit()
    db.refresh(new_record)
    
    student = db.query(DBUser).filter(DBUser.id == student_uuid).first()
    
    return {
        "message": "Attendance marked successfully",
        "student_name": student.full_name if student else "Unknown",
        "date": attendance_date,
        "period": f"{period_hour}:00-{period_hour+1}:00"
    }