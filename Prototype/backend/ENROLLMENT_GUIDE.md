# Enrollment Script Usage

## Quick Start

1. **Install dependencies:**
   ```bash
   cd Prototype/backend
   pip install -r requirements_enroll.txt
   ```

2. **Prepare your data:**
   - Create a zip file with images named as `rollno.jpg` (e.g., `12345.jpg`, `67890.jpg`)
   - Place the zip at: `Prototype/backend/data/enrollments.zip`

3. **Run the script:**
   ```bash
   python enroll_from_zip.py
   ```

## Configuration

Edit `enroll_from_zip.py` to change:
- `DEFAULT_ROLE`: Set to `"student"` or `"faculty"`
- `ZIP_PATH`: Change zip file location if needed

## Expected Output

```
Starting enrollment process...
✓ Extracted to /path/to/extracted
Found 50 images
✓ Enrolled: 12345
✓ Enrolled: 67890
...
✓ Successfully enrolled 50/50 users
✓ Enrollment complete!
```

## Troubleshooting

- **"No face detected"**: Ensure images have clear, frontal faces
- **"Multiple faces detected"**: Script uses first face, but ideally use single-person photos
- **Database errors**: Ensure PostgreSQL is running and `.env` is configured correctly

## Important Note

⚠️ The `face_recognition` library uses dlib's model (128-d embeddings). If your frontend `face-api.js` uses different dimensions (e.g., 512-d), you'll need to adjust the database schema and use a compatible model.
