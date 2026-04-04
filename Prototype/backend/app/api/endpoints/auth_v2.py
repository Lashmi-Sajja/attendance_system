# app/api/endpoints/auth_v2.py
"""Authentication endpoints using new schema (students/faculty tables)"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.middleware.rate_limiter import rate_limiter
from app.services import student_service, faculty_service, face_service

router = APIRouter()

class LoginResponse:
    pass

@router.post("/login")
async def login_with_face(
    request: Request,
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Login with facial recognition.
    Accepts a JPEG/PNG image; extracts a 512-dim ArcFace embedding server-side.
    Tries student first, then faculty.
    """
    # Rate limit
    await rate_limiter.check_rate_limit(request, max_requests=10)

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

    # Try faculty first — faculty/admin takes priority over student
    # (a person enrolled in both tables should get the elevated role)
    faculty = faculty_service.identify_faculty_by_face(db, embedding)

    if faculty:
        role = "admin" if faculty["is_admin"] else "faculty"
        access_token = create_access_token(
            data={
                "sub": str(faculty["faculty_id"]),
                "role": role,
                "department": faculty["department"]
            },
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": str(faculty["faculty_id"]),
            "user_type": role,
            "user_info": {"department": faculty["department"]}
        }

    # Try student
    student = student_service.identify_student_by_face(db, embedding)

    if student:
        student_details = student_service.get_student_by_roll_no(db, student["roll_no"])

        access_token = create_access_token(
            data={
                "sub": student["roll_no"],
                "role": "student",
                "class_id": student["class_id"]
            },
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": student["roll_no"],
            "user_type": "student",
            "user_info": student_details or {}
        }

    # Not recognized
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Face not recognized. Please enroll first."
    )
