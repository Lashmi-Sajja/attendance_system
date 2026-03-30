"""
Minimal enrollment script to populate database from zip files containing rollno.jpg images.
Processes all .zip files in Prototype/backend/data/
Uses DeepFace for face embedding generation (compatible with Python 3.13)
"""
import os
import zipfile
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.user import User
from app.config import DATABASE_URL
from deepface import DeepFace
import numpy as np

# Configuration
DATA_DIR = Path(__file__).parent / "data"
EXTRACT_DIR = Path(__file__).parent / "data" / "extracted"
DEFAULT_ROLE = "student"  # Change to "faculty" if needed

def extract_all_zips():
    """Extract all zip files to temporary directory."""
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    
    zip_files = list(DATA_DIR.glob("*.zip"))
    if not zip_files:
        print("❌ No zip files found in data directory")
        return False
    
    print(f"Found {len(zip_files)} zip files")
    for zip_path in zip_files:
        print(f"  Extracting: {zip_path.name}")
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            zip_ref.extractall(EXTRACT_DIR)
    
    print(f"✓ Extracted all to {EXTRACT_DIR}")
    return True

def generate_embedding(image_path: Path):
    """Generate 128-d face embedding from image using DeepFace."""
    try:
        # Use Facenet model which generates 128-d embeddings
        embedding_objs = DeepFace.represent(
            img_path=str(image_path),
            model_name="Facenet",
            enforce_detection=True,
            detector_backend="opencv"
        )
        
        if not embedding_objs:
            raise ValueError(f"No face detected in {image_path.name}")
        
        # Get the first face embedding
        embedding = embedding_objs[0]["embedding"]
        
        return embedding
        
    except Exception as e:
        raise ValueError(f"Error processing {image_path.name}: {str(e)}")

def enroll_users(chunk_size=50):
    """Process all images in chunks and insert into database."""
    engine = create_engine(DATABASE_URL)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        image_files = list(EXTRACT_DIR.rglob("*.jpg")) + list(EXTRACT_DIR.rglob("*.jpeg")) + list(EXTRACT_DIR.rglob("*.png"))
        
        if not image_files:
            print("❌ No image files found in zip")
            return
        
        print(f"Found {len(image_files)} images")
        print(f"Processing in chunks of {chunk_size}...\n")
        
        success_count = 0
        failed_count = 0
        
        for idx, img_path in enumerate(image_files, 1):
            try:
                roll_no = img_path.stem
                
                # Skip if already enrolled
                existing = db.query(User).filter(User.full_name == roll_no).first()
                if existing:
                    continue
                
                # Generate embedding
                embedding = generate_embedding(img_path)
                
                # Create user
                user = User(
                    full_name=roll_no,
                    role=DEFAULT_ROLE,
                    face_embedding=embedding
                )
                
                db.add(user)
                success_count += 1
                print(f"[{idx}/{len(image_files)}] ✓ {roll_no}")
                
                # Commit in chunks
                if idx % chunk_size == 0:
                    db.commit()
                    print(f"  → Saved chunk (total: {success_count})\n")
                
            except Exception as e:
                db.rollback()
                failed_count += 1
                print(f"[{idx}/{len(image_files)}] ✗ {img_path.name}: {str(e)[:60]}")
        
        # Commit remaining
        db.commit()
        
        print(f"\n{'='*50}")
        print(f"✓ Enrolled: {success_count}")
        print(f"✗ Failed: {failed_count}")
        print(f"{'='*50}")
        
    finally:
        db.close()

if __name__ == "__main__":
    print("Starting enrollment process...")
    
    if not extract_all_zips():
        exit(1)
    
    enroll_users()
    
    print("\n✓ Enrollment complete!")
