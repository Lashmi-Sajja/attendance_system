from sqlalchemy import (
    Column,
    String,
    Integer,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID

from app.models.base import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    code = Column(String(16), nullable=False, unique=True)
    name = Column(String(64), nullable=False, unique=True)


class Section(Base):
    __tablename__ = "sections"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    department_id = Column(UUID(as_uuid=True), ForeignKey("departments.id"), nullable=False)
    year_of_study = Column(Integer, nullable=False)
    section_code = Column(String(32), nullable=False)

    __table_args__ = (
        CheckConstraint("year_of_study IN (1, 2, 3, 4)", name="ck_sections_year"),
        UniqueConstraint("department_id", "year_of_study", "section_code", name="uq_section_unique"),
    )


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    subject_code = Column(String(32), nullable=False, unique=True)
    subject_name = Column(String(128), nullable=False)


class FacultySubjectAllocation(Base):
    __tablename__ = "faculty_subject_allocations"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    faculty_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    subject_id = Column(UUID(as_uuid=True), ForeignKey("subjects.id"), nullable=False)
    section_id = Column(UUID(as_uuid=True), ForeignKey("sections.id"), nullable=False)
    academic_term = Column(String(32), nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "faculty_id",
            "subject_id",
            "section_id",
            "academic_term",
            name="uq_faculty_subject_section_term",
        ),
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), primary_key=True)
    roll_no = Column(String(32), nullable=False, unique=True)
    section_id = Column(UUID(as_uuid=True), ForeignKey("sections.id"), nullable=False)


class ManualAttendanceNote(Base):
    __tablename__ = "manual_attendance_notes"

    id = Column(UUID(as_uuid=True), primary_key=True, server_default=text("uuid_generate_v4()"))
    attendance_record_id = Column(Integer, ForeignKey("attendance_records.id"), nullable=False)
    note = Column(Text, nullable=True)
