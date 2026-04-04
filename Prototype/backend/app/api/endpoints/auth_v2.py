# app/api/endpoints/auth_v2.py
"""Authentication endpoints using new schema (students/faculty tables)"""
import logging
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.core.security import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.middleware.rate_limiter import rate_limiter
from app.services import student_service, faculty_service, face_service
from app.config import COOKIE_SECURE

logger = logging.getLogger(__name__)

router = APIRouter()

COOKIE_NAME = "access_token"
# SameSite=none required for cross-origin (Netlify → Render) in production.
# SameSite=lax works for local dev (localhost ports are same-site per spec).
COOKIE_SAMESITE = "none" if COOKIE_SECURE else "lax"


def _set_auth_cookie(response: JSONResponse, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        max_age=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        path="/",
    )


@router.post("/login")
async def login_with_face(
    request: Request,
    image: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Login with facial recognition.
    Sets an HttpOnly cookie with the JWT — token is never exposed to JavaScript.
    Returns user_type, user_id, user_info for frontend routing.
    """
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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    # Try faculty first — admin/faculty role takes priority
    faculty = faculty_service.identify_faculty_by_face(db, embedding)

    if faculty:
        role = "admin" if faculty["is_admin"] else "faculty"
        token = create_access_token(
            data={
                "sub": str(faculty["faculty_id"]),
                "role": role,
                "department": faculty["department"]
            },
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        logger.info("login_success", extra={"user_id": str(faculty["faculty_id"]), "role": role})
        response = JSONResponse({
            "user_id": str(faculty["faculty_id"]),
            "user_type": role,
            "user_info": {"department": faculty["department"]}
        })
        _set_auth_cookie(response, token)
        return response

    # Try student
    student = student_service.identify_student_by_face(db, embedding)

    if student:
        student_details = student_service.get_student_by_roll_no(db, student["roll_no"])
        token = create_access_token(
            data={
                "sub": student["roll_no"],
                "role": "student",
                "class_id": student["class_id"]
            },
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        logger.info("login_success", extra={"user_id": student["roll_no"], "role": "student"})
        response = JSONResponse({
            "user_id": student["roll_no"],
            "user_type": "student",
            "user_info": student_details or {}
        })
        _set_auth_cookie(response, token)
        return response

    logger.warning("login_failed", extra={"reason": "face_not_recognized"})
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Face not recognized. Please enroll first."
    )


@router.post("/logout")
async def logout():
    """Clear the auth cookie."""
    response = JSONResponse({"message": "Logged out"})
    response.delete_cookie(
        key=COOKIE_NAME,
        path="/",
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        httponly=True,
    )
    return response
