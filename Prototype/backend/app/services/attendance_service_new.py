# app/services/attendance_service_new.py
"""Service for attendance operations using new schema"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import date

def mark_attendance(db: Session, roll_no: str, session_id: int) -> dict:
    """
    Mark attendance for a student in a session
    Returns: attendance record
    """
    # Atomic insert — ON CONFLICT (roll_no, session_id) eliminates the TOCTOU
    # race between the old SELECT check and INSERT.
    insert_query = text("""
        INSERT INTO attendance (roll_no, session_id, marked_at)
        VALUES (:roll_no, :session_id, NOW())
        ON CONFLICT (roll_no, session_id) DO NOTHING
        RETURNING attendance_id, marked_at
    """)

    result = db.execute(insert_query, {
        "roll_no": roll_no,
        "session_id": session_id
    }).fetchone()

    if result is None:
        db.rollback()
        raise ValueError("Attendance already marked for this session")

    db.commit()
    
    return {
        "attendance_id": result.attendance_id,
        "roll_no": roll_no,
        "session_id": session_id,
        "marked_at": result.marked_at
    }


def get_session_attendance(db: Session, session_id: int) -> List[dict]:
    """Get all attendance records for a session"""
    query = text("""
        SELECT 
            a.attendance_id, a.roll_no, a.marked_at,
            s.class_id,
            c.department, c.year, c.section
        FROM attendance a
        JOIN students s ON a.roll_no = s.roll_no
        JOIN classes c ON s.class_id = c.class_id
        WHERE a.session_id = :session_id
        ORDER BY a.marked_at
    """)
    
    results = db.execute(query, {"session_id": session_id}).fetchall()
    
    return [{
        "attendance_id": r.attendance_id,
        "roll_no": r.roll_no,
        "marked_at": r.marked_at,
        "class_id": r.class_id,
        "department": r.department,
        "year": r.year,
        "section": r.section
    } for r in results]


def get_attendance_percentage(db: Session, roll_no: str) -> List[dict]:
    """
    Per-subject attendance percentage for a student.
    Returns attended / total_sessions * 100 for each subject assigned to the student's class.
    """
    query = text("""
        SELECT
            sub.subject_id,
            sub.subject_name,
            fa.assign_id,
            fa.total_sessions,
            COUNT(a.attendance_id) AS attended
        FROM faculty_assignments fa
        JOIN subjects sub ON fa.subject_id = sub.subject_id
        JOIN students st ON st.class_id = fa.class_id
        LEFT JOIN active_sessions ase ON ase.assign_id = fa.assign_id
        LEFT JOIN attendance a ON a.session_id = ase.session_id AND a.roll_no = :roll_no
        WHERE st.roll_no = :roll_no
        GROUP BY sub.subject_id, sub.subject_name, fa.assign_id, fa.total_sessions
        ORDER BY sub.subject_name
    """)

    rows = db.execute(query, {"roll_no": roll_no}).fetchall()

    result = []
    for r in rows:
        total = r.total_sessions or 0
        attended = r.attended or 0
        percentage = round((attended / total * 100), 1) if total > 0 else 0.0
        result.append({
            "subject_id": r.subject_id,
            "subject_name": r.subject_name,
            "total_sessions": total,
            "attended": attended,
            "percentage": percentage,
            "at_risk": percentage < 75.0 and total > 0,
        })

    return result


def get_student_attendance(db: Session, roll_no: str, start_date: Optional[date] = None, end_date: Optional[date] = None) -> List[dict]:
    """Get attendance records for a student"""
    if start_date and end_date:
        query = text("""
            SELECT 
                a.attendance_id, a.marked_at,
                s.session_id, s.session_date,
                sub.subject_name,
                c.department, c.year, c.section
            FROM attendance a
            JOIN active_sessions s ON a.session_id = s.session_id
            JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
            JOIN subjects sub ON fa.subject_id = sub.subject_id
            JOIN classes c ON fa.class_id = c.class_id
            WHERE a.roll_no = :roll_no 
            AND s.session_date BETWEEN :start_date AND :end_date
            ORDER BY s.session_date DESC, a.marked_at DESC
        """)
        results = db.execute(query, {
            "roll_no": roll_no,
            "start_date": start_date,
            "end_date": end_date
        }).fetchall()
    else:
        query = text("""
            SELECT 
                a.attendance_id, a.marked_at,
                s.session_id, s.session_date,
                sub.subject_name,
                c.department, c.year, c.section
            FROM attendance a
            JOIN active_sessions s ON a.session_id = s.session_id
            JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
            JOIN subjects sub ON fa.subject_id = sub.subject_id
            JOIN classes c ON fa.class_id = c.class_id
            WHERE a.roll_no = :roll_no
            ORDER BY s.session_date DESC, a.marked_at DESC
            LIMIT 50
        """)
        results = db.execute(query, {"roll_no": roll_no}).fetchall()
    
    return [{
        "attendance_id": r.attendance_id,
        "marked_at": r.marked_at,
        "session_id": r.session_id,
        "session_date": r.session_date,
        "subject_name": r.subject_name,
        "department": r.department,
        "year": r.year,
        "section": r.section
    } for r in results]
