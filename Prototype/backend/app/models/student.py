# app/models/student.py
from sqlalchemy import Column, String, Integer, ForeignKey
from pgvector.sqlalchemy import Vector
from .base import Base

class Student(Base):
    __tablename__ = 'students'
    
    roll_no = Column(String(20), primary_key=True)
    student_face_embedding = Column(Vector(512), nullable=False)
    class_id = Column(Integer, ForeignKey('classes.class_id'), nullable=False)
