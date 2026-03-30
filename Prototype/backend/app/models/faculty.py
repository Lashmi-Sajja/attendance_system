# app/models/faculty.py
from sqlalchemy import Column, Integer, String
from pgvector.sqlalchemy import Vector
from .base import Base

class Faculty(Base):
    __tablename__ = 'faculty'
    
    faculty_id = Column(Integer, primary_key=True, autoincrement=True)
    faculty_face_embedding = Column(Vector(128), nullable=False)
    department = Column(String(50), nullable=False)
