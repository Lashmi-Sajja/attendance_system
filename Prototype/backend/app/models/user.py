# app/models/user.py
from sqlalchemy import Column, String, text
from sqlalchemy.dialects.postgresql import UUID
from pgvector.sqlalchemy import Vector
from .base import Base

class User(Base):
    __tablename__ = 'users'
    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    full_name = Column(String, nullable=False)
    roll_number = Column(String, unique=True, nullable=True)
    role = Column(String, nullable=False)
    face_embedding = Column(Vector(128), nullable=False)
