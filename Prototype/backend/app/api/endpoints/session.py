from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.session import SessionCreate, SessionResponse, SessionEnd
from app.schemas.user import User
from app.core.security import get_current_user
from app.services import session_service
from app.models.user import User as UserModel
from uuid import UUID

router = APIRouter()

@router.post("/start-session", response_model=SessionResponse)
def start_session(
    session_data: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "faculty":
        raise HTTPException(status_code=403, detail="Only faculty can start sessions")
    
    new_session = session_service.start_session(
        db, current_user.id, session_data.class_name, session_data.period_hour
    )
    
    # Get faculty name
    faculty = db.query(UserModel).filter(UserModel.id == current_user.id).first()
    
    return SessionResponse(
        session_id=new_session.id,
        faculty_id=new_session.faculty_id,
        faculty_name=faculty.full_name,
        class_name=session_service.get_session_label(db, new_session),
        period_hour=new_session.period_hour,
        session_date=new_session.session_date,
        started_at=new_session.started_at,
        is_active=new_session.is_active
    )

@router.post("/end-session/{session_id}", response_model=SessionEnd)
def end_session(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if current_user.role != "faculty":
        raise HTTPException(status_code=403, detail="Only faculty can end sessions")
    
    count = session_service.end_session(db, session_id, current_user.id)
    
    return SessionEnd(
        message="Session ended successfully",
        total_students_present=count
    )

@router.get("/active-session", response_model=SessionResponse)
def get_active_session(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    session = session_service.get_active_session(
        db,
        user_id=current_user.id,
        user_role=current_user.role,
    )
    
    if not session:
        raise HTTPException(status_code=404, detail="No active session found")
    
    # Get faculty name
    faculty = db.query(UserModel).filter(UserModel.id == session.faculty_id).first()
    
    return SessionResponse(
        session_id=session.id,
        faculty_id=session.faculty_id,
        faculty_name=faculty.full_name,
        class_name=session_service.get_session_label(db, session),
        period_hour=session.period_hour,
        session_date=session.session_date,
        started_at=session.started_at,
        is_active=session.is_active
    )
