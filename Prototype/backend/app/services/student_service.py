# app/services/student_service.py
"""Service for student operations using new schema"""
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text

# Conservative starting threshold for InsightFace buffalo_l (512-dim ArcFace embeddings).
# Genuine pairs typically score 0.50–0.80 cosine similarity; 0.50 is intentionally
# low to avoid false rejections during initial rollout.
# CALIBRATE UPWARD after real enrollment testing — target ~0.65–0.70.
ARCFACE_SIMILARITY_THRESHOLD = 0.50

def identify_student_by_face(db: Session, live_embedding: List[float]) -> Optional[dict]:
    """
    Identify student by facial embedding (1-vs-N search)
    Returns: dict with roll_no, class_id, similarity or None
    """
    query = text("""
        SELECT
            roll_no, class_id,
            (1 - (student_face_embedding <=> :embedding)) as similarity
        FROM students
        WHERE (1 - (student_face_embedding <=> :embedding)) > :threshold
        ORDER BY similarity DESC
        LIMIT 1
    """)
    
    result = db.execute(query, {
        "embedding": str(live_embedding),
        "threshold": ARCFACE_SIMILARITY_THRESHOLD
    }).fetchone()
    
    if result:
        return {
            "roll_no": result.roll_no,
            "class_id": result.class_id,
            "similarity": float(result.similarity)
        }
    return None


def verify_student_face(db: Session, roll_no: str, live_embedding: List[float]) -> bool:
    """
    Verify student face (1-vs-1 verification)
    """
    query = text("""
        SELECT (1 - (student_face_embedding <=> :embedding)) as similarity
        FROM students
        WHERE roll_no = :roll_no
    """)
    
    result = db.execute(query, {
        "embedding": str(live_embedding),
        "roll_no": roll_no
    }).scalar()
    
    return result is not None and float(result) > ARCFACE_SIMILARITY_THRESHOLD


def get_student_by_roll_no(db: Session, roll_no: str) -> Optional[dict]:
    """Get student details by roll number"""
    query = text("""
        SELECT s.roll_no, s.class_id, c.department, c.year, c.section
        FROM students s
        JOIN classes c ON s.class_id = c.class_id
        WHERE s.roll_no = :roll_no
    """)
    
    result = db.execute(query, {"roll_no": roll_no}).fetchone()
    
    if result:
        return {
            "roll_no": result.roll_no,
            "class_id": result.class_id,
            "department": result.department,
            "year": result.year,
            "section": result.section
        }
    return None
