from sqlalchemy import Column, Integer, String, Date, ForeignKey, UniqueConstraint
from pgvector.sqlalchemy import Vector
from .base import Base

class Class(Base):
    __tablename__ = 'classes'
    class_id = Column(Integer, primary_key=True, autoincrement=True)
    batch_year = Column(Integer, nullable=False)
    department = Column(String(50), nullable=False)
    year = Column(Integer, nullable=False)
    section = Column(String(10), nullable=False)
    
    __table_args__ = (
        UniqueConstraint('batch_year', 'department', 'year', 'section', name='unique_class'),
    )

class Student(Base):
    __tablename__ = 'students'
    roll_no = Column(String(20), primary_key=True)
    student_face_embedding = Column(Vector(128), nullable=False)
    class_id = Column(Integer, ForeignKey('classes.class_id'), nullable=False)

class Faculty(Base):
    __tablename__ = 'faculty'
    faculty_id = Column(Integer, primary_key=True, autoincrement=True)
    faculty_face_embedding = Column(Vector(128), nullable=False)
    department = Column(String(50), nullable=False)

class Subject(Base):
    __tablename__ = 'subjects'
    subject_id = Column(Integer, primary_key=True, autoincrement=True)
    subject_name = Column(String(100), nullable=False, unique=True)

class FacultyAssignment(Base):
    __tablename__ = 'faculty_assignments'
    assign_id = Column(Integer, primary_key=True, autoincrement=True)
    faculty_id = Column(Integer, ForeignKey('faculty.faculty_id'), nullable=False)
    subject_id = Column(Integer, ForeignKey('subjects.subject_id'), nullable=False)
    class_id = Column(Integer, ForeignKey('classes.class_id'), nullable=False)
    total_sessions = Column(Integer, default=0, nullable=False)
    
    __table_args__ = (
        UniqueConstraint('faculty_id', 'subject_id', 'class_id', name='unique_assignment'),
    )

class Attendance(Base):
    __tablename__ = 'attendance'
    attendance_id = Column(Integer, primary_key=True, autoincrement=True)
    roll_no = Column(String(20), ForeignKey('students.roll_no'), nullable=False)
    assign_id = Column(Integer, ForeignKey('faculty_assignments.assign_id'), nullable=False)
    attendance_date = Column(Date, nullable=False)
    sessions_attended = Column(Integer, nullable=False)
    
    __table_args__ = (
        UniqueConstraint('roll_no', 'assign_id', 'attendance_date', name='unique_attendance'),
    )
