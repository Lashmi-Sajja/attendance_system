# app/services/session_service_new.py
"""Service for session operations using new schema"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import date, datetime

def start_session(db: Session, assign_id: int) -> dict:
    """
    Start a new attendance session
    Returns: session details
    """
    # Atomic insert — ON CONFLICT handles the TOCTOU race.
    # If a session row for (assign_id, today) already exists, DO NOTHING and
    # RETURNING yields no row; we then inspect the existing row to decide.
    insert_query = text("""
        INSERT INTO active_sessions (assign_id, session_date, started_at, is_active)
        VALUES (:assign_id, CURRENT_DATE, NOW(), true)
        ON CONFLICT (assign_id, session_date) DO NOTHING
        RETURNING session_id, started_at, true AS is_new
    """)
    result = db.execute(insert_query, {"assign_id": assign_id}).fetchone()

    if result is None:
        # Row already existed — check whether it is active or can be reactivated.
        existing = db.execute(text("""
            SELECT session_id, is_active
            FROM active_sessions
            WHERE assign_id = :assign_id AND session_date = CURRENT_DATE
        """), {"assign_id": assign_id}).fetchone()

        if existing.is_active:
            db.rollback()
            raise ValueError("Session already active for this assignment today")

        # Reactivate the ended session (no total_sessions increment — not a new session).
        result = db.execute(text("""
            UPDATE active_sessions
            SET is_active = true, started_at = NOW(), ended_at = NULL
            WHERE session_id = :session_id
            RETURNING session_id, started_at
        """), {"session_id": existing.session_id}).fetchone()
        db.commit()
    else:
        # Genuinely new session — increment the counter.
        db.execute(text("""
            UPDATE faculty_assignments
            SET total_sessions = total_sessions + 1
            WHERE assign_id = :assign_id
        """), {"assign_id": assign_id})
        db.commit()

    return {
        "session_id": result.session_id,
        "started_at": result.started_at
    }


def end_session(db: Session, session_id: int) -> bool:
    """End an active session"""
    query = text("""
        UPDATE active_sessions
        SET is_active = false, ended_at = NOW()
        WHERE session_id = :session_id AND is_active = true
        RETURNING session_id
    """)
    
    result = db.execute(query, {"session_id": session_id}).fetchone()
    db.commit()
    
    return result is not None


def get_active_sessions(db: Session, class_id: Optional[int] = None) -> List[dict]:
    """
    Get all active sessions
    Optionally filter by class_id
    """
    if class_id:
        query = text("""
            SELECT 
                s.session_id, s.started_at, s.session_date,
                fa.assign_id, fa.faculty_id,
                sub.subject_name,
                c.department, c.year, c.section,
                f.department as faculty_dept
            FROM active_sessions s
            JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
            JOIN subjects sub ON fa.subject_id = sub.subject_id
            JOIN classes c ON fa.class_id = c.class_id
            JOIN faculty f ON fa.faculty_id = f.faculty_id
            WHERE s.is_active = true AND c.class_id = :class_id
            ORDER BY s.started_at DESC
        """)
        results = db.execute(query, {"class_id": class_id}).fetchall()
    else:
        query = text("""
            SELECT 
                s.session_id, s.started_at, s.session_date,
                fa.assign_id, fa.faculty_id,
                sub.subject_name,
                c.department, c.year, c.section,
                f.department as faculty_dept
            FROM active_sessions s
            JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
            JOIN subjects sub ON fa.subject_id = sub.subject_id
            JOIN classes c ON fa.class_id = c.class_id
            JOIN faculty f ON fa.faculty_id = f.faculty_id
            WHERE s.is_active = true
            ORDER BY s.started_at DESC
        """)
        results = db.execute(query).fetchall()
    
    return [{
        "session_id": r.session_id,
        "started_at": r.started_at,
        "session_date": r.session_date,
        "assign_id": r.assign_id,
        "faculty_id": r.faculty_id,
        "subject_name": r.subject_name,
        "department": r.department,
        "year": r.year,
        "section": r.section,
        "faculty_dept": r.faculty_dept
    } for r in results]


def get_session_history(db: Session, faculty_id: int) -> List[dict]:
    """
    Past (ended) sessions for a faculty member, most recent first.
    Includes attendance count per session.
    """
    query = text("""
        SELECT
            ase.session_id, ase.session_date, ase.started_at, ase.ended_at,
            sub.subject_name,
            c.class_id, c.department, c.year, c.section,
            COUNT(a.attendance_id) AS attendance_count
        FROM active_sessions ase
        JOIN faculty_assignments fa ON ase.assign_id = fa.assign_id
        JOIN subjects sub ON fa.subject_id = sub.subject_id
        JOIN classes c ON fa.class_id = c.class_id
        LEFT JOIN attendance a ON a.session_id = ase.session_id
        WHERE fa.faculty_id = :faculty_id
          AND ase.is_active = FALSE
        GROUP BY ase.session_id, ase.session_date, ase.started_at, ase.ended_at,
                 sub.subject_name, c.class_id, c.department, c.year, c.section
        ORDER BY ase.session_date DESC, ase.started_at DESC
    """)

    rows = db.execute(query, {"faculty_id": faculty_id}).fetchall()

    return [{
        "session_id": r.session_id,
        "session_date": r.session_date,
        "started_at": r.started_at,
        "ended_at": r.ended_at,
        "subject_name": r.subject_name,
        "class_id": r.class_id,
        "department": r.department,
        "year": r.year,
        "section": r.section,
        "attendance_count": r.attendance_count,
    } for r in rows]


def get_session_faculty(db: Session, session_id: int) -> Optional[int]:
    """Get faculty_id for a session"""
    query = text("""
        SELECT fa.faculty_id
        FROM active_sessions s
        JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
        WHERE s.session_id = :session_id
    """)

    result = db.execute(query, {"session_id": session_id}).scalar()
    return result


def get_session_class_id(db: Session, session_id: int) -> Optional[int]:
    """Get class_id for a session (used to validate student belongs to correct class)"""
    query = text("""
        SELECT fa.class_id
        FROM active_sessions s
        JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
        WHERE s.session_id = :session_id
    """)
    return db.execute(query, {"session_id": session_id}).scalar()
