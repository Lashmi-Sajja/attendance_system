# app/schemas/token.py
from pydantic import BaseModel
import uuid # Import uuid

class Token(BaseModel):
    access_token: str
    token_type: str
    user_id: uuid.UUID
    username: str
    user_type: str

    class Config:
        from_attributes = True

class TokenData(BaseModel):
    user_id: str | None = None
    role: str | None = None
