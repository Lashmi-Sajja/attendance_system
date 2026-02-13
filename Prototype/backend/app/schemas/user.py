# app/schemas/user.py
from pydantic import BaseModel
import uuid
from typing import List

class UserBase(BaseModel):
    full_name: str
    role: str # 'student' or 'faculty'

class UserCreate(UserBase):
    # This schema would be used for programmatic creation where embedding is already known
    face_embedding: List[float] # Expecting a list of floats for the embedding

class UserEnroll(UserBase):
    # This schema is for enrolling users via admin API, accepting base64 image
    image_base64: str # Base64 encoded image string

class User(UserBase):
    id: uuid.UUID
    # face_embedding is omitted for security in API responses

    class Config:
        from_attributes = True

class UserLogin(BaseModel):
    # This schema will be used for the /login-with-face endpoint
    face_embedding: List[float] # Expecting a list of floats for the embedding