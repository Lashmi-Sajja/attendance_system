# app/api/endpoints/auth_v2.py
"""Authentication endpoints using new schema (students/faculty tables)"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List

from app.database import get_db
from app.core.security import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.middleware.rate_limiter import rate_limiter
from app.services import student_service, faculty_service

router = APIRouter()

class FaceLoginRequest(BaseModel):
    face_embedding: List[float]

class LoginResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: str
    user_type: str
    user_info: dict

@router.post("/login", response_model=LoginResponse)
async def login_with_face(
    request: Request,
    login_data: FaceLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Login with facial recognition (new schema)
    Tries student first, then faculty
    """
    # Rate limit
    await rate_limiter.check_rate_limit(request, max_requests=10)
    
    if not login_data.face_embedding or len(login_data.face_embedding) != 128:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid face embedding (must be 128 dimensions)"
        )
    
    # Try student first
    student = student_service.identify_student_by_face(db, login_data.face_embedding)
    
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
    
    # Try faculty
    faculty = faculty_service.identify_faculty_by_face(db, login_data.face_embedding)
    
    if faculty:
        access_token = create_access_token(
            data={
                "sub": str(faculty["faculty_id"]),
                "role": "faculty",
                "department": faculty["department"]
            },
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user_id": str(faculty["faculty_id"]),
            "user_type": "faculty",
            "user_info": {"department": faculty["department"]}
        }
    
    # Not recognized
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Face not recognized. Please enroll first."
    )
