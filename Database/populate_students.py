#!/usr/bin/env python3
"""
Populate students table from photos organized by year and branch
Photos are named with roll numbers (e.g., 23WH1A0501.jpg)
"""
import os
import sys
import psycopg2
from pathlib import Path
import cv2
import numpy as np
from insightface.app import FaceAnalysis

# Database connection
DB_CONFIG = {
    'dbname': 'attendance_db',
    'user': 'attendance_user',
    'password': 'AttendanceSecure2026!',
    'host': 'localhost',
    'port': '5432'
}

# Data folder path
DATA_FOLDER = Path(__file__).parent.parent / 'data'

def extract_class_info(roll_no):
    """Extract batch_year, department, year, section from roll number"""
    # Example: 23WH1A0501 -> batch=2023, dept=CSE, year=2, section=A
    # Pattern: YY WH 1 A XXXX where A is section
    
    if len(roll_no) < 10:
        return None
    
    batch_year = 2000 + int(roll_no[:2])
    section = roll_no[6]
    
    # Map department code to name
    dept_code = roll_no[7:9]
    dept_map = {
        '05': 'CSE',
        '04': 'ECE', 
        '02': 'EEE',
        '12': 'IT',
        '66': 'AIML'
    }
    department = dept_map.get(dept_code, 'UNKNOWN')
    
    # Calculate year based on current year vs batch year
    current_year = 2026
    year = current_year - batch_year + 1
    if year < 1:
        year = 1
    elif year > 4:
        year = 4
    
    return batch_year, department, year, section

_face_app = None

def _get_face_app() -> FaceAnalysis:
    global _face_app
    if _face_app is None:
        app = FaceAnalysis(name="buffalo_l", allowed_modules=["detection", "recognition"])
        app.prepare(ctx_id=-1, det_thresh=0.5, det_size=(640, 640))
        _face_app = app
    return _face_app

def generate_face_embedding(image_path):
    """Generate 512-d ArcFace embedding from image using InsightFace buffalo_l"""
    try:
        img = cv2.imread(str(image_path))
        if img is None:
            print(f"  ⚠ Could not decode image: {image_path}")
            return None

        app = _get_face_app()
        faces = app.get(img)

        if not faces:
            print(f"  ⚠ No face detected in {image_path}")
            return None

        # Pick largest face by bounding-box area
        best = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        return best.embedding.tolist()
    except Exception as e:
        print(f"  ✗ Error processing {image_path}: {e}")
        return None

def get_or_create_class(conn, batch_year, department, year, section):
    """Get class_id or create new class"""
    cur = conn.cursor()
    
    # Check if class exists
    cur.execute("""
        SELECT class_id FROM classes 
        WHERE batch_year=%s AND department=%s AND year=%s AND section=%s
    """, (batch_year, department, year, section))
    
    result = cur.fetchone()
    if result:
        return result[0]
    
    # Create new class
    cur.execute("""
        INSERT INTO classes (batch_year, department, year, section)
        VALUES (%s, %s, %s, %s)
        RETURNING class_id
    """, (batch_year, department, year, section))
    
    class_id = cur.fetchone()[0]
    conn.commit()
    return class_id

def populate_students():
    """Main function to populate students from photos"""
    conn = psycopg2.connect(**DB_CONFIG)
    
    total = 0
    success = 0
    skipped = 0
    
    print("🔍 Scanning for student photos...")
    
    # Iterate through year folders
    for year_folder in sorted(DATA_FOLDER.iterdir()):
        if not year_folder.is_dir():
            continue
        
        # Skip 2022 folder (contains RAR files)
        if year_folder.name == '2022':
            print(f"\n⊘ Skipping {year_folder.name} (contains RAR archives - extract first)")
            continue
            
        print(f"\n📁 Processing {year_folder.name}...")
        
        # Find all image files recursively
        for img_path in year_folder.rglob('*'):
            if img_path.suffix.lower() not in ['.jpg', '.jpeg', '.png', '.jfif']:
                continue
            
            # Extract roll number from filename
            roll_no = img_path.stem.upper()
            
            # Skip if not a valid roll number pattern
            if not roll_no.startswith(('22', '23', '24', '25')):
                continue
            
            total += 1
            
            # Extract class information
            class_info = extract_class_info(roll_no)
            if not class_info:
                print(f"  ⚠ Invalid roll number format: {roll_no}")
                skipped += 1
                continue
            
            batch_year, department, year, section = class_info
            
            # Check if student already exists
            cur = conn.cursor()
            cur.execute("SELECT roll_no FROM students WHERE roll_no=%s", (roll_no,))
            if cur.fetchone():
                print(f"  ⊘ {roll_no} already exists")
                skipped += 1
                continue
            
            # Generate face embedding
            print(f"  ⚙ Processing {roll_no} ({department} {year}{section})...")
            embedding = generate_face_embedding(str(img_path))
            
            if embedding is None:
                skipped += 1
                continue
            
            # Get or create class
            class_id = get_or_create_class(conn, batch_year, department, year, section)
            
            # Insert student
            try:
                cur.execute("""
                    INSERT INTO students (roll_no, student_face_embedding, class_id)
                    VALUES (%s, %s, %s)
                """, (roll_no, embedding, class_id))
                conn.commit()
                print(f"  ✓ Added {roll_no}")
                success += 1
            except Exception as e:
                print(f"  ✗ Failed to add {roll_no}: {e}")
                conn.rollback()
                skipped += 1
    
    conn.close()
    
    print(f"\n{'='*50}")
    print(f"📊 Summary:")
    print(f"  Total photos: {total}")
    print(f"  Successfully added: {success}")
    print(f"  Skipped: {skipped}")
    print(f"{'='*50}")

if __name__ == "__main__":
    try:
        populate_students()
    except KeyboardInterrupt:
        print("\n\n⚠ Interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        sys.exit(1)
