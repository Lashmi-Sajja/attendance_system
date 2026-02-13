# app/api/endpoints/admin.py
from fastapi import APIRouter, Depends, HTTPException, status, File, UploadFile, Form
from sqlalchemy.orm import Session
import base64
from typing import List, Optional
import uuid # Added

from app.schemas.user import UserEnroll, User as UserSchema # UserSchema for response model
from app.models.user import User as DBUser # DBUser for database operations
from app.services import face_embedding_service
from app.database import get_db

router = APIRouter()

# For simplicity, a basic admin API key check. In a real app, this would be more robust.
ADMIN_API_KEY = "supersecretadminkey" # This should be loaded from environment variables

@router.post("/enroll-user", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def enroll_user(
    full_name: str = Form(...),
    role: str = Form(...),
    file: UploadFile = File(...),
    admin_key: str = Form(...),
    db: Session = Depends(get_db)
):
    if admin_key != ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin key"
        )
    
    # Check if user already exists by full_name
    if db.query(DBUser).filter(DBUser.full_name == full_name).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="User with this full_name already exists"
        )

    # Read image content
    image_bytes = await file.read()

    # Generate face embedding
    face_embedding = face_embedding_service.generate_embedding_from_image(image_bytes)

    if face_embedding is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No face detected in the provided image, or image is invalid."
        )

    # Create new user in the database
    new_user = DBUser(
        full_name=full_name,
        role=role,
        face_embedding=face_embedding # This will be stored as an array of floats
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return new_user

# Optional: Endpoint to verify if a user's face embedding is stored
@router.get("/user/{user_id}/embedding-status")
def get_user_embedding_status(user_id: uuid.UUID, db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    
    return {"user_id": user_id, "has_embedding": user.face_embedding is not None}
