# Implementation Plan: Session-Based Attendance

## Phase 1: Database Setup

### Step 1.1: Create Migration
- [ ] Create Alembic migration file
- [ ] Add `attendance_sessions` table
- [ ] Add `session_id` column to `attendance_records`

### Step 1.2: Run Migration
```bash
cd backend
alembic revision --autogenerate -m "add_attendance_sessions"
alembic upgrade head
```

## Phase 2: Backend Implementation

### Step 2.1: Create Models
- [ ] `backend/app/models/session.py` - AttendanceSession model

### Step 2.2: Create Schemas
- [ ] `backend/app/schemas/session.py` - SessionCreate, SessionResponse schemas

### Step 2.3: Create Service Layer
- [ ] `backend/app/services/session_service.py`
  - `start_session(db, faculty_id, class_name, period_hour)`
  - `end_session(db, session_id, faculty_id)`
  - `get_active_session(db, session_date, period_hour)`
  - `validate_session_active(db, session_id)`

### Step 2.4: Update Existing Services
- [ ] `backend/app/services/attendance_service.py`
  - Modify `verify_student_identity_and_mark_attendance()` to accept session_id
  - Add session validation

### Step 2.5: Create API Endpoints
- [ ] `backend/app/api/endpoints/session.py`
  - POST `/start-session`
  - POST `/end-session/{session_id}`
  - GET `/active-session`

### Step 2.6: Update Existing Endpoints
- [ ] `backend/app/api/endpoints/attendance.py`
  - Modify `/verify-faculty` to accept and validate session_id
  - Modify `/verify-student` to accept session_id and link to session

### Step 2.7: Update Main Router
- [ ] `backend/app/main.py` - Include session router

## Phase 3: Frontend Implementation

### Step 3.1: Faculty Dashboard
- [ ] `frontend/faculty_dashboard.html`
  - Add "Start Session" form
  - Add active session display
  - Add "End Session" button

### Step 3.2: Student Dashboard
- [ ] `frontend/student_dashboard.html`
  - Add active session display
  - Show "No active session" message when needed
  - Enable/disable attendance button based on session

### Step 3.3: Update Attendance Flow
- [ ] `frontend/mark_attendance_faculty_scan.html`
  - Fetch active session before starting
  - Pass session_id to verify-faculty API
  - Automatically mark attendance after successful faculty verification (no student self-scan)

### Step 3.4: Update JavaScript
- [ ] `frontend/static/script.js`
  - Add `fetchActiveSession()` function
  - Add `startSession()` function (faculty)
  - Add `endSession()` function (faculty)
  - Update `verifyFacultyAndMarkAttendance()` to include session_id and mark attendance automatically

## Phase 4: Testing

### Step 4.1: Backend Testing
- [ ] Test session creation
- [ ] Test duplicate session prevention
- [ ] Test session validation
- [ ] Test attendance marking with session
- [ ] Test session expiry

### Step 4.2: Frontend Testing
- [ ] Test faculty start/end session flow
- [ ] Test student view active session
- [ ] Test attendance marking with active session
- [ ] Test error handling (no active session)

### Step 4.3: Integration Testing
- [ ] Full flow: Faculty starts → Student marks → Faculty ends
- [ ] Test with multiple students
- [ ] Test session expiry scenarios

## Phase 5: Deployment

### Step 5.1: Database Migration
```bash
alembic upgrade head
```

### Step 5.2: Backend Deployment
```bash
# Restart backend server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Step 5.3: Frontend Deployment
- Deploy updated HTML/JS files
- Clear browser cache

## File Structure

```
backend/
├── app/
│   ├── models/
│   │   └── session.py (NEW)
│   ├── schemas/
│   │   └── session.py (NEW)
│   ├── services/
│   │   ├── session_service.py (NEW)
│   │   └── attendance_service.py (MODIFY)
│   └── api/
│       └── endpoints/
│           ├── session.py (NEW)
│           └── attendance.py (MODIFY)
└── alembic/
    └── versions/
        └── xxx_add_attendance_sessions.py (NEW)

frontend/
├── faculty_dashboard.html (MODIFY)
├── student_dashboard.html (MODIFY)
├── mark_attendance_faculty_scan.html (MODIFY)
└── static/
    └── script.js (MODIFY)
```

## Estimated Timeline
- Phase 1: 30 minutes
- Phase 2: 2-3 hours
- Phase 3: 2 hours
- Phase 4: 1-2 hours
- Phase 5: 30 minutes

**Total: 6-8 hours**

## Priority Order
1. Database setup (Phase 1)
2. Backend session creation (Phase 2.1-2.5)
3. Backend attendance modification (Phase 2.6)
4. Frontend faculty UI (Phase 3.1)
5. Frontend student UI (Phase 3.2-3.4)
6. Testing and deployment (Phase 4-5)
