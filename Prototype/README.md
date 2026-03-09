# Attendance System Prototype

## Setup Instructions

### Backend Setup

1. **Install dependencies:**
```bash
cd Prototype/backend
pip install -r requirements.txt
```

2. **Configure environment:**
Edit `.env` file with your database credentials:
```
DATABASE_URL=postgresql://username:password@localhost:5432/attendance_db
JWT_SECRET=your-secret-key-here
```

3. **Setup database:**
```bash
# Run migrations
alembic upgrade head

# Create dummy data (optional)
python create_dummy_timetable.py
```

4. **Run backend:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

1. **Serve frontend files:**
```bash
cd Prototype/frontend
python -m http.server 8080
```

2. **Access the application:**
- Open browser: `http://localhost:8080`
- Enter server IP: `localhost:8000`
- Login with face scan

## Features Implemented

### Student Features:
- ✅ Face-based login
- ✅ Mark attendance (2-step: faculty scan → student scan)
- ✅ View personal attendance records

### Faculty Features:
- ✅ Face-based login
- ✅ View class attendance
- ✅ Manual attendance marking

## API Endpoints

- `POST /api/auth/login-with-face` - Login with facial recognition
- `POST /api/attendance/verify-faculty` - Verify faculty presence
- `POST /api/attendance/verify-student` - Verify student and mark attendance
- `GET /api/attendance/student/me` - Get student's attendance records
- `GET /api/attendance/faculty/view` - View class attendance
- `POST /api/attendance/manual-mark` - Manual attendance marking
- `POST /api/timetable/classes` - Create class room
- `POST /api/timetable/entries` - Create timetable slot
- `GET /api/timetable/daily` - List timetable for a day
- `GET /api/timetable/active` - Get active timetable slot from server time

## Timetable Test Data

```bash
cd Prototype/backend
alembic upgrade head
python scripts/seed_timetable_test_data.py --file data/timetable_test_data.json
```

## Tech Stack

- **Backend:** Python FastAPI
- **Frontend:** HTML/CSS/JavaScript
- **Database:** PostgreSQL with pgvector
- **Face Recognition:** face_recognition library
