# app/services/admin_service.py
"""Admin service — student/faculty enrollment and timetable assignment management."""

from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text


# ---------------------------------------------------------------------------
# Student enrollment
# ---------------------------------------------------------------------------

def enroll_student(
    db: Session,
    roll_no: str,
    class_id: int,
    embedding: List[float],
    student_name: Optional[str] = None,
) -> dict:
    """
    Insert a student row. Returns the created student or raises ValueError if
    the roll number already exists.
    """
    result = db.execute(
        text("""
            INSERT INTO students (roll_no, class_id, student_face_embedding, student_name)
            VALUES (:roll_no, :class_id, :embedding, :student_name)
            ON CONFLICT (roll_no) DO NOTHING
            RETURNING roll_no
        """),
        {"roll_no": roll_no, "class_id": class_id,
         "embedding": str(embedding), "student_name": student_name},
    ).fetchone()

    if result is None:
        raise ValueError(f"Student {roll_no} is already enrolled")

    db.commit()
    return {"roll_no": roll_no, "class_id": class_id, "student_name": student_name}


# ---------------------------------------------------------------------------
# Faculty enrollment
# ---------------------------------------------------------------------------

def enroll_faculty(
    db: Session,
    department: str,
    embedding: List[float],
    faculty_name: Optional[str] = None,
) -> dict:
    """
    Insert a faculty row. Returns the new faculty_id.
    Faculty rows have no natural unique key besides face embedding, so
    duplicate detection is not attempted here — caller is responsible.
    """
    result = db.execute(
        text("""
            INSERT INTO faculty (department, faculty_face_embedding, faculty_name)
            VALUES (:department, :embedding, :faculty_name)
            RETURNING faculty_id
        """),
        {"department": department, "embedding": str(embedding),
         "faculty_name": faculty_name},
    ).fetchone()

    db.commit()
    return {"faculty_id": result.faculty_id, "department": department,
            "faculty_name": faculty_name}


# ---------------------------------------------------------------------------
# Assignment management
# ---------------------------------------------------------------------------

def get_all_assignments(db: Session) -> List[dict]:
    """List all timetable assignments with subject and class details."""
    rows = db.execute(text("""
        SELECT
            fa.assign_id, fa.faculty_id, fa.total_sessions,
            f.faculty_name, f.department AS faculty_department,
            s.subject_id, s.subject_name,
            c.class_id, c.batch_year, c.department, c.year, c.section
        FROM faculty_assignments fa
        JOIN faculty f ON fa.faculty_id = f.faculty_id
        JOIN subjects s ON fa.subject_id = s.subject_id
        JOIN classes c ON fa.class_id = c.class_id
        ORDER BY c.department, c.year, c.section, s.subject_name
    """)).fetchall()

    return [{
        "assign_id": r.assign_id,
        "faculty_id": r.faculty_id,
        "faculty_name": r.faculty_name,
        "faculty_department": r.faculty_department,
        "subject_id": r.subject_id,
        "subject_name": r.subject_name,
        "class_id": r.class_id,
        "batch_year": r.batch_year,
        "department": r.department,
        "year": r.year,
        "section": r.section,
        "total_sessions": r.total_sessions,
    } for r in rows]


def create_assignment(
    db: Session,
    faculty_id: int,
    subject_id: int,
    class_id: int,
) -> dict:
    """
    Create a faculty assignment. Raises ValueError if the assignment already exists.
    """
    result = db.execute(
        text("""
            INSERT INTO faculty_assignments (faculty_id, subject_id, class_id)
            VALUES (:faculty_id, :subject_id, :class_id)
            ON CONFLICT ON CONSTRAINT unique_assignment DO NOTHING
            RETURNING assign_id
        """),
        {"faculty_id": faculty_id, "subject_id": subject_id, "class_id": class_id},
    ).fetchone()

    if result is None:
        raise ValueError("This assignment already exists")

    db.commit()
    return {"assign_id": result.assign_id, "faculty_id": faculty_id,
            "subject_id": subject_id, "class_id": class_id}


def delete_assignment(db: Session, assign_id: int) -> bool:
    """
    Delete an assignment. Returns False if it didn't exist.
    Raises ValueError if active sessions exist for this assignment.
    """
    active = db.execute(
        text("SELECT 1 FROM active_sessions WHERE assign_id=:id AND is_active=TRUE"),
        {"id": assign_id},
    ).fetchone()

    if active:
        raise ValueError("Cannot delete assignment with an active session in progress")

    result = db.execute(
        text("DELETE FROM faculty_assignments WHERE assign_id=:id"),
        {"id": assign_id},
    )
    db.commit()
    return result.rowcount == 1


# ---------------------------------------------------------------------------
# Subject helpers (needed to create assignments)
# ---------------------------------------------------------------------------

def get_all_subjects(db: Session) -> List[dict]:
    rows = db.execute(text("SELECT subject_id, subject_name FROM subjects ORDER BY subject_name")).fetchall()
    return [{"subject_id": r.subject_id, "subject_name": r.subject_name} for r in rows]


def create_subject(db: Session, subject_name: str) -> dict:
    result = db.execute(
        text("""
            INSERT INTO subjects (subject_name)
            VALUES (:name)
            ON CONFLICT (subject_name) DO NOTHING
            RETURNING subject_id
        """),
        {"name": subject_name},
    ).fetchone()

    if result is None:
        raise ValueError(f"Subject '{subject_name}' already exists")

    db.commit()
    return {"subject_id": result.subject_id, "subject_name": subject_name}
