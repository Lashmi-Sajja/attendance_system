# Attendance System - Quick Guide

## Setup (One-time)

1. **Start Database**
   ```bash
   cd full_app
   docker-compose up -d
   ```

2. **Create Database Schema**
   ```bash
   ./create_schema.sh
   ```

## Daily Usage

### Start Servers
```bash
start_servers.bat
```
This starts:
- Backend API: http://localhost:8000
- Frontend: http://localhost:8080

### Enroll Students (Automated)
```bash
enroll_simple.bat
```
- Scans all images in `C:\Users\durga\Downloads\2024 Batch Photos`
- Extracts roll numbers from filenames
- Generates face embeddings automatically
- Stores in database

**Image naming:** `24WH1A0527.jpg` or any filename containing roll number

## Files You Need

### Root Directory
- `start_servers.bat` - Start backend + frontend
- `enroll_simple.bat` - Enroll students from images
- `create_schema.sh` - Database setup (one-time)
- `README.md` - This file

### Backend
- `Prototype/backend/enroll_rollnumbers_only.py` - Enrollment script
- `Prototype/backend/app/` - FastAPI application
- `Prototype/backend/alembic/` - Database migrations

### Frontend
- `Prototype/frontend/` - Web interface

### Database
- `full_app/docker-compose.yml` - PostgreSQL with pgvector

## Database Structure

**Table: users**
- `id` - UUID
- `roll_number` - Student roll number (e.g., 24WH1A0527)
- `role` - "student" or "faculty"
- `face_embedding` - 128D vector for facial recognition

## Troubleshooting

**Database not starting?**
```bash
cd full_app
docker-compose down
docker-compose up -d
```

**Port conflicts?**
- Database uses port 5433
- Backend uses port 8000
- Frontend uses port 8080

**Re-enroll students?**
Just run `enroll_simple.bat` again - it updates existing records.
