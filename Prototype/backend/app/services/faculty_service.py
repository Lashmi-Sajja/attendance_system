# app/services/faculty_service.py
"""Service for faculty operations using new schema"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

# Conservative starting threshold for InsightFace buffalo_l (512-dim ArcFace embeddings).
# Genuine pairs typically score 0.50–0.80 cosine similarity; 0.50 is intentionally
# low to avoid false rejections during initial rollout.
# CALIBRATE UPWARD after real enrollment testing — target ~0.65–0.70.
ARCFACE_SIMILARITY_THRESHOLD = 0.50

def identify_faculty_by_face(db: Session, live_embedding: List[float]) -> Optional[dict]:
    """
    Identify faculty by facial embedding (1-vs-N search)
    Returns: dict with faculty_id, department, similarity or None
    """
    query = text("""
        SELECT
            faculty_id, department, is_admin,
            (1 - (faculty_face_embedding <=> :embedding)) as similarity
        FROM faculty
        WHERE (1 - (faculty_face_embedding <=> :embedding)) > :threshold
        ORDER BY similarity DESC
        LIMIT 1
    """)

    result = db.execute(query, {
        "embedding": str(live_embedding),
        "threshold": ARCFACE_SIMILARITY_THRESHOLD
    }).fetchone()

    if result:
        return {
            "faculty_id": result.faculty_id,
            "department": result.department,
            "is_admin": result.is_admin,
            "similarity": float(result.similarity)
        }
    return None


def verify_faculty_face(db: Session, faculty_id: int, live_embedding: List[float]) -> bool:
    """
    Verify faculty face (1-vs-1 verification)
    """
    query = text("""
        SELECT (1 - (faculty_face_embedding <=> :embedding)) as similarity
        FROM faculty
        WHERE faculty_id = :faculty_id
    """)
    
    result = db.execute(query, {
        "embedding": str(live_embedding),
        "faculty_id": faculty_id
    }).scalar()
    
    return result is not None and float(result) > ARCFACE_SIMILARITY_THRESHOLD


def get_faculty_assignments(db: Session, faculty_id: int) -> List[dict]:
    """Get all assignments for a faculty member"""
    query = text("""
        SELECT 
            fa.assign_id, fa.total_sessions,
            s.subject_id, s.subject_name,
            c.class_id, c.department, c.year, c.section
        FROM faculty_assignments fa
        JOIN subjects s ON fa.subject_id = s.subject_id
        JOIN classes c ON fa.class_id = c.class_id
        WHERE fa.faculty_id = :faculty_id
        ORDER BY c.department, c.year, c.section
    """)
    
    results = db.execute(query, {"faculty_id": faculty_id}).fetchall()
    
    return [{
        "assign_id": r.assign_id,
        "total_sessions": r.total_sessions,
        "subject_id": r.subject_id,
        "subject_name": r.subject_name,
        "class_id": r.class_id,
        "department": r.department,
        "year": r.year,
        "section": r.section
    } for r in results]
