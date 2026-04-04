# app/api/endpoints/session_v2.py
"""Session management endpoints using new schema"""
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)
from pydantic import BaseModel
from typing import List, Optional

from app.database import get_db
from app.core.security import get_current_user
from app.services import session_service_new, faculty_service

router = APIRouter()

class StartSessionRequest(BaseModel):
    assign_id: int

class SessionResponse(BaseModel):
    session_id: int
    started_at: str
    message: str

@router.post("/start", response_model=SessionResponse)
async def start_session(
    request_data: StartSessionRequest,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Start a new attendance session (faculty only)"""
    if current_user.get("role") not in ("faculty", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty can start sessions"
        )
    
    try:
        session = session_service_new.start_session(db, request_data.assign_id)
        logger.info("session_started", extra={
            "faculty_id": current_user.get("sub"),
            "assign_id": request_data.assign_id,
            "session_id": session["session_id"],
        })
        return {
            "session_id": session["session_id"],
            "started_at": str(session["started_at"]),
            "message": "Session started successfully"
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e)
        )

@router.post("/end/{session_id}")
async def end_session(
    session_id: int,
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """End an active session (faculty only)"""
    if current_user.get("role") not in ("faculty", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty can end sessions"
        )
    
    success = session_service_new.end_session(db, session_id)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or already ended"
        )

    logger.info("session_ended", extra={"faculty_id": current_user.get("sub"), "session_id": session_id})
    return {"message": "Session ended successfully"}

@router.get("/active")
async def get_active_sessions(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all active sessions (filtered by student's class if student)"""
    class_id = None
    
    if current_user.get("role") == "student":
        class_id = current_user.get("class_id")
    
    sessions = session_service_new.get_active_sessions(db, class_id)
    
    return {"sessions": sessions}

@router.get("/history")
async def get_session_history(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get past (ended) sessions for the current faculty, with attendance count per session."""
    if current_user.get("role") not in ("faculty", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty can view session history"
        )

    faculty_id = int(current_user.get("sub"))
    history = session_service_new.get_session_history(db, faculty_id)

    return {"faculty_id": faculty_id, "sessions": history}


@router.get("/faculty/assignments")
async def get_faculty_assignments(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all assignments for current faculty"""
    if current_user.get("role") not in ("faculty", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only faculty can view assignments"
        )
    
    faculty_id = int(current_user.get("sub"))
    assignments = faculty_service.get_faculty_assignments(db, faculty_id)
    
    return {"assignments": assignments}
