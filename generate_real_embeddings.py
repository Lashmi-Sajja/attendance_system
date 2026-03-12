#!/usr/bin/env python3
"""
Generate real face-api.js embeddings from all 382 CSE student photos
"""
import sys
import subprocess
import tempfile
import json
import os
from pathlib import Path

# Add the backend to Python path
sys.path.append('/home/slesha/wings-AI/contributed_attendance/attendance_system/Prototype/backend')

from app.database import SessionLocal
from app.models.user import User

def generate_embedding_from_image(image_path):
    """Generate face-api.js embedding using Node.js"""
    
    node_script = f"""
const faceapi = require('face-api.js');
const canvas = require('canvas');
const {{ Canvas, Image, ImageData }} = canvas;
faceapi.env.monkeyPatch({{ Canvas, Image, ImageData }});

async function processImage() {{
    try {{
        await faceapi.nets.tinyFaceDetector.loadFromDisk('./models');
        await faceapi.nets.faceLandmark68Net.loadFromDisk('./models');
        await faceapi.nets.faceRecognitionNet.loadFromDisk('./models');
        
        const img = await canvas.loadImage('{image_path}');
        
        const detection = await faceapi.detectSingleFace(img, new faceapi.TinyFaceDetectorOptions())
            .withFaceLandmarks()
            .withFaceDescriptor();
            
        if (detection && detection.descriptor) {{
            console.log(JSON.stringify(Array.from(detection.descriptor)));
        }} else {{
            console.log('null');
        }}
    }} catch (error) {{
        console.log('null');
    }}
}}

processImage();
"""
    
    try:
        with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
            f.write(node_script)
            script_path = f.name
        
        result = subprocess.run(
            ['node', script_path],
            capture_output=True,
            text=True,
            cwd='/home/slesha/wings-AI/contributed_attendance/attendance_system/Prototype/frontend/static'
        )
        
        os.unlink(script_path)
        
        if result.returncode == 0 and result.stdout.strip() != 'null':
            embedding = json.loads(result.stdout.strip())
            return embedding if len(embedding) == 128 else None
        return None
            
    except:
        return None

def main():
    print("Generating real face-api.js embeddings for all 382 CSE students...")
    
    db = SessionLocal()
    
    try:
        # Get all CSE students
        students = db.query(User).filter(User.role == 'student').all()
        
        # Find students with actual image files
        valid_students = []
        for student in students:
            roll_no = student.full_name
            
            # Look for image file
            image_path = None
            for section in ['CSE-A', 'CSE-B', 'CSE-C', 'CSE-D', 'CSE-E', 'CSE-F']:
                section_dir = Path(f'/home/slesha/wings-AI/contributed_attendance/attendance_system/data/2024/CSE/{section}')
                if section_dir.exists():
                    for ext in ['.jpg', '.jpeg', '.png']:
                        potential_path = section_dir / f"{roll_no}{ext}"
                        if potential_path.exists():
                            image_path = str(potential_path)
                            break
                if image_path:
                    break
            
            if image_path:
                valid_students.append((student, image_path))
        
        print(f"Found {len(valid_students)} CSE students with photos")
        
        success_count = 0
        failed_count = 0
        
        for i, (student, image_path) in enumerate(valid_students, 1):
            print(f"Processing {i}/{len(valid_students)}: {student.full_name}")
            
            # Generate real face-api.js embedding
            embedding = generate_embedding_from_image(image_path)
            
            if embedding and len(embedding) == 128:
                student.face_embedding = embedding
                db.commit()
                print(f"  ✅ Updated real embedding")
                success_count += 1
            else:
                print(f"  ❌ Failed to generate embedding")
                failed_count += 1
        
        print(f"\nReal embedding generation complete:")
        print(f"  Success: {success_count}")
        print(f"  Failed: {failed_count}")
        print(f"  Total: {len(valid_students)}")
        
        # Also update faculty
        print(f"\nUpdating faculty embedding...")
        faculty = db.query(User).filter(User.role == 'faculty').first()
        if faculty:
            faculty_photo = "/home/slesha/wings-AI/contributed_attendance/attendance_system/Screenshot From 2026-03-09 10-49-06.png"
            faculty_embedding = generate_embedding_from_image(faculty_photo)
            if faculty_embedding:
                faculty.face_embedding = faculty_embedding
                db.commit()
                print(f"  ✅ Updated faculty embedding")
            else:
                print(f"  ❌ Failed to generate faculty embedding")
        
        print(f"\n🎯 System ready! Try logging in at http://localhost:8080")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()
