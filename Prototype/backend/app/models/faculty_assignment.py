# app/models/faculty_assignment.py
from sqlalchemy import Column, Integer, ForeignKey, UniqueConstraint
from .base import Base

class FacultyAssignment(Base):
    __tablename__ = 'faculty_assignments'
    
    assign_id = Column(Integer, primary_key=True, autoincrement=True)
    faculty_id = Column(Integer, ForeignKey('faculty.faculty_id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.subject_id'), nullable=False)
    class_id = Column(Integer, ForeignKey('classes.class_id'), nullable=False)
    total_sessions = Column(Integer, nullable=False, default=0)
    
    __table_args__ = (
        UniqueConstraint('faculty_id', 'subject_id', 'class_id', name='unique_assignment'),
    )
