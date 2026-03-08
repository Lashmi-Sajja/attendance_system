# app/api/endpoints/admin.py
from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy.orm import Session
from typing import List
import uuid

from app.schemas.user import UserEnrollWithEmbedding, User as UserSchema
from app.models.user import User as DBUser
from app.database import get_db

router = APIRouter()

# For simplicity, a basic admin API key check. In a real app, this would be more robust.
ADMIN_API_KEY = "supersecretadminkey" # This should be loaded from environment variables

@router.post("/enroll-user", response_model=UserSchema, status_code=status.HTTP_201_CREATED)
async def enroll_user(
    enroll_data: UserEnrollWithEmbedding,
    admin_key: str = Body(...),
    db: Session = Depends(get_db)
):
    if admin_key != ADMIN_API_KEY:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid admin key"
        )
    
    # The face embedding is now provided directly from the frontend
    if not enroll_data.face_embedding:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No face embedding provided."
        )

    # Check if user already exists by full_name or roll_number
    existing_user = None
    if enroll_data.roll_number:
        existing_user = db.query(DBUser).filter(DBUser.roll_number == enroll_data.roll_number).first()
    if not existing_user:
        existing_user = db.query(DBUser).filter(DBUser.full_name == enroll_data.full_name).first()
    
    if existing_user:
        # UPDATE existing user with new face embedding
        existing_user.face_embedding = enroll_data.face_embedding
        existing_user.full_name = enroll_data.full_name
        existing_user.roll_number = enroll_data.roll_number
        existing_user.role = enroll_data.role
        db.commit()
        db.refresh(existing_user)
        return existing_user
    
    # Create new user in the database
    new_user = DBUser(
        full_name=enroll_data.full_name,
        roll_number=enroll_data.roll_number,
        role=enroll_data.role,
        face_embedding=enroll_data.face_embedding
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
