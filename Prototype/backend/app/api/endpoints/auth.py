# app/api/endpoints/auth.py
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List

from app.schemas.user import UserLogin
from app.schemas.token import Token
from app.services import user_service
from app.core.security import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from app.database import get_db
from app.middleware.rate_limiter import rate_limiter

router = APIRouter()

@router.post("/login-with-face", response_model=Token)
async def login_with_face(
    request: Request,
    user_login: UserLogin,
    db: Session = Depends(get_db)
):
    # Rate limit: 10 login attempts per minute per IP
    await rate_limiter.check_rate_limit(request, max_requests=10)
    
    user = user_service.identify_user_by_face_embedding(db, user_login.face_embedding)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not identify user",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    access_token = create_access_token(
        data={"sub": str(user.id), "role": user.role}, expires_delta=access_token_expires
    )
    return {
        "access_token": access_token,
        "token_type": "bearer",
        "user_id": user.id,
        "username": user.full_name,
        "user_type": user.role,
    }
