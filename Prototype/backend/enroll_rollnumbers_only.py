import psycopg2
import os
import cv2
import numpy as np
from pathlib import Path
import re
import urllib.request

print("=" * 60)
print("Automated Enrollment - Roll Numbers Only")
print("=" * 60)

image_folder = input("\nEnter image folder path: ").strip('"')

# Download face detection model if not exists
model_dir = "models"
os.makedirs(model_dir, exist_ok=True)

prototxt = f"{model_dir}/deploy.prototxt"
caffemodel = f"{model_dir}/res10_300x300_ssd_iter_140000.caffemodel"

if not os.path.exists(prototxt):
    print("\nDownloading face detection model...")
    urllib.request.urlretrieve(
        "https://raw.githubusercontent.com/opencv/opencv/master/samples/dnn/face_detector/deploy.prototxt",
        prototxt
    )
    urllib.request.urlretrieve(
        "https://raw.githubusercontent.com/opencv/opencv_3rdparty/dnn_samples_face_detector_20170830/res10_300x300_ssd_iter_140000.caffemodel",
        caffemodel
    )

# Load face detector
net = cv2.dnn.readNetFromCaffe(prototxt, caffemodel)

def extract_face_embedding(image_path):
    """Extract 128D face embedding from image"""
    image = cv2.imread(image_path)
    if image is None:
        return None
    
    (h, w) = image.shape[:2]
    blob = cv2.dnn.blobFromImage(cv2.resize(image, (300, 300)), 1.0, (300, 300), (104.0, 177.0, 123.0))
    net.setInput(blob)
    detections = net.forward()
    
    max_confidence = 0
    face_roi = None
    
    for i in range(detections.shape[2]):
        confidence = detections[0, 0, i, 2]
        if confidence > max_confidence and confidence > 0.5:
            max_confidence = confidence
            box = detections[0, 0, i, 3:7] * np.array([w, h, w, h])
            (startX, startY, endX, endY) = box.astype("int")
            face_roi = image[startY:endY, startX:endX]
    
    if face_roi is None:
        return None
    
    face_resized = cv2.resize(face_roi, (128, 128))
    face_gray = cv2.cvtColor(face_resized, cv2.COLOR_BGR2GRAY)
    embedding = face_gray.flatten().astype(float)
    embedding = (embedding - embedding.mean()) / (embedding.std() + 1e-7)
    
    embedding_128 = []
    chunk_size = len(embedding) // 128
    for i in range(128):
        start = i * chunk_size
        end = start + chunk_size
        embedding_128.append(float(np.mean(embedding[start:end])))
    
    return embedding_128

# Scan all images recursively
print(f"\nScanning all subfolders for images...")
valid_extensions = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
images_to_process = []

for root, dirs, files in os.walk(image_folder):
    for f in files:
        if Path(f).suffix.lower() in valid_extensions:
            roll_match = re.search(r'(\d{2}WH[1!Ii]A[0-9A-Z]{4})', f, re.IGNORECASE)
            if roll_match:
                roll = roll_match.group(1).upper()
                img_path = os.path.join(root, f)
                images_to_process.append((roll, img_path))

print(f"Found {len(images_to_process)} images with roll numbers")

# Connect to database
conn = psycopg2.connect(
    host="127.0.0.1",
    port=5433,
    database="attendance_full",
    user="attendance_user",
    password="attendance_password"
)
cur = conn.cursor()

print(f"\nProcessing images...\n")

success = 0
failed = 0

for roll, img_path in images_to_process:
    try:
        embedding = extract_face_embedding(img_path)
        
        if embedding is None:
            print(f"[NO FACE] {roll}")
            failed += 1
            continue
        
        # Check if user exists
        cur.execute("SELECT id, full_name FROM users WHERE roll_number = %s", (roll,))
        existing = cur.fetchone()
        
        if existing:
            # Update existing user
            cur.execute(
                "UPDATE users SET face_embedding = %s WHERE id = %s",
                (str(embedding), existing[0])
            )
            print(f"[OK] UPDATED - {roll} ({existing[1]})")
        else:
            # Create new user with roll number as name
            cur.execute(
                "INSERT INTO users (full_name, roll_number, role, face_embedding) VALUES (%s, %s, %s, %s)",
                (roll, roll, 'student', str(embedding))
            )
            print(f"[OK] CREATED - {roll}")
        
        conn.commit()
        success += 1
        
    except Exception as e:
        print(f"[ERROR] {roll} - {str(e)[:50]}")
        failed += 1

cur.close()
conn.close()

print(f"\n{'='*60}")
print(f"FINAL SUMMARY")
print(f"{'='*60}")
print(f"Successfully processed: {success}/{len(images_to_process)}")
print(f"Failed (no face/error): {failed}/{len(images_to_process)}")
print(f"{'='*60}")
print("\nAll students enrolled with roll numbers!")
print("Names can be updated later if needed.")
