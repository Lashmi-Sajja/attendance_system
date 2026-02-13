# app/services/user_service.py
from typing import List
from sqlalchemy.orm import Session
from sqlalchemy import text
import uuid

from app.models.user import User as DBUser
from app.schemas.user import User as SchemaUser

# Define a similarity threshold for facial recognition
# Higher threshold = stricter matching = fewer false positives
# Cosine similarity: 1.0 = identical, 0.0 = completely different
SIMILARITY_THRESHOLD = 0.95  # Increased from 0.90 for stricter verification

def get_user_by_id(db: Session, user_id: uuid.UUID):
    return db.query(DBUser).filter(DBUser.id == user_id).first()



def identify_user_by_face_embedding(db: Session, live_embedding: List[float]):
    """
    Identifies a user by their facial embedding using a 1-vs-N search.
    This function will be used for the login process.
    """
    # The query calculates cosine similarity and filters by a threshold.
    # We pass the embedding list directly as a parameter.
    query = text("""
        SELECT
            id, full_name, role, face_embedding,
            (1 - (face_embedding <=> :live_embedding)) as similarity
        FROM users
        WHERE (1 - (face_embedding <=> :live_embedding)) > :threshold
        ORDER BY similarity DESC
        LIMIT 1
    """)

    result = db.execute(query, {"live_embedding": str(live_embedding), "threshold": SIMILARITY_THRESHOLD}).fetchone()

    if result:
        user_data = {
            "id": result.id,
            "full_name": result.full_name,
            "role": result.role,
        }
        return SchemaUser(**user_data)
    return None

def identify_faculty_by_face_embedding(db: Session, live_embedding: List[float]):
    """
    Identifies a faculty member by their facial embedding using a 1-vs-N search.
    Only searches among faculty users.
    """
    query = text("""
        SELECT
            id, full_name, role, face_embedding,
            (1 - (face_embedding <=> :live_embedding)) as similarity
        FROM users
        WHERE role = 'faculty' 
        AND (1 - (face_embedding <=> :live_embedding)) > :threshold
        ORDER BY similarity DESC
        LIMIT 1
    """)

    result = db.execute(query, {"live_embedding": str(live_embedding), "threshold": SIMILARITY_THRESHOLD}).fetchone()

    if result:
        user_data = {
            "id": result.id,
            "full_name": result.full_name,
            "role": result.role,
        }
        return SchemaUser(**user_data)
    return None

def verify_face_embedding_1_to_1(db: Session, user_id: uuid.UUID, live_embedding: List[float]):
    """
    Verifies a live embedding against a specific user's stored embedding (1-vs-1 verification).
    This function will be used during the two-step attendance process.
    """
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        return False
    
    # Robust check for embedding presence and validity before use
    if user.face_embedding is None or (isinstance(user.face_embedding, (list, tuple)) and not user.face_embedding):
        return False
    
    # Calculate similarity between the live embedding and the specific user's stored embedding
    query = text("""
        SELECT
            (1 - (:live_embedding <=> face_embedding)) as similarity
        FROM users
        WHERE id = :user_id
    """)

    raw_result = db.execute(query, {"live_embedding": str(live_embedding), "user_id": user_id})
    result = raw_result.scalar()

    if result is not None:
        try:
            similarity = float(result)
            print(f"DEBUG: User {user.full_name} (ID: {user_id}) - Similarity: {similarity:.4f}, Threshold: {SIMILARITY_THRESHOLD}")
            if similarity > SIMILARITY_THRESHOLD:
                return True
        except (ValueError, TypeError):
            # If casting to float fails for some reason, consider it not verified
            return False
    return False