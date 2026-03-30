# API Endpoints Update - V2 (New Schema)

## Overview

New API endpoints (`/api/v2/*`) that use the production schema (students/faculty tables). Old endpoints (`/api/*`) still work with the old schema (users table).

---

## Authentication

### POST `/api/v2/auth/login`

Login with facial recognition.

**Request:**
```json
{
  "face_embedding": [0.1, 0.2, ..., 0.128]  // 128-dim array
}
```

**Response:**
```json
{
  "access_token": "eyJ...",
  "token_type": "bearer",
  "user_id": "CSE3A0001" or "123",
  "user_type": "student" or "faculty",
  "user_info": {
    "roll_no": "CSE3A0001",
    "department": "CSE",
    "year": 3,
    "section": "A"
  }
}
```

**Rate Limit:** 10 requests/minute per IP

---

## Sessions (Faculty)

### POST `/api/v2/sessions/start`

Start a new attendance session.

**Headers:**
```
Authorization: Bearer <token>
```

**Request:**
```json
{
  "assign_id": 123
}
```

**Response:**
```json
{
  "session_id": 456,
  "started_at": "2026-03-08T23:00:00",
  "message": "Session started successfully"
}
```

**Errors:**
- 403: Not faculty
- 409: Session already active

---

### POST `/api/v2/sessions/end/{session_id}`

End an active session.

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "message": "Session ended successfully"
}
```

---

### GET `/api/v2/sessions/active`

Get all active sessions (filtered by student's class if student).

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "sessions": [
    {
      "session_id": 456,
      "started_at": "2026-03-08T23:00:00",
      "session_date": "2026-03-08",
      "assign_id": 123,
      "faculty_id": 5,
      "subject_name": "Data Structures",
      "department": "CSE",
      "year": 3,
      "section": "A",
      "faculty_dept": "CSE"
    }
  ]
}
```

---

### GET `/api/v2/sessions/faculty/assignments`

Get all assignments for current faculty.

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "assignments": [
    {
      "assign_id": 123,
      "total_sessions": 15,
      "subject_id": 1,
      "subject_name": "Data Structures",
      "class_id": 1,
      "department": "CSE",
      "year": 3,
      "section": "A"
    }
  ]
}
```

---

## Attendance

### POST `/api/v2/attendance/mark`

Mark attendance for student (requires faculty face verification).

**Headers:**
```
Authorization: Bearer <token>
```

**Request:**
```json
{
  "session_id": 456,
  "faculty_face_embedding": [0.1, 0.2, ..., 0.128]
}
```

**Response:**
```json
{
  "message": "Attendance marked successfully",
  "attendance_id": 789,
  "marked_at": "2026-03-08T23:05:00"
}
```

**Rate Limit:** 20 requests/minute per IP

**Errors:**
- 403: Not student
- 404: Session not found
- 401: Faculty face verification failed
- 409: Attendance already marked

---

### GET `/api/v2/attendance/session/{session_id}`

Get attendance for a session (faculty only).

**Headers:**
```
Authorization: Bearer <token>
```

**Response:**
```json
{
  "session_id": 456,
  "total_present": 45,
  "records": [
    {
      "attendance_id": 789,
      "roll_no": "CSE3A0001",
      "marked_at": "2026-03-08T23:05:00",
      "class_id": 1,
      "department": "CSE",
      "year": 3,
      "section": "A"
    }
  ]
}
```

---

### GET `/api/v2/attendance/student`

Get attendance records for current student.

**Headers:**
```
Authorization: Bearer <token>
```

**Query Parameters:**
- `start_date` (optional): YYYY-MM-DD
- `end_date` (optional): YYYY-MM-DD

**Response:**
```json
{
  "roll_no": "CSE3A0001",
  "total_records": 25,
  "records": [
    {
      "attendance_id": 789,
      "marked_at": "2026-03-08T23:05:00",
      "session_id": 456,
      "session_date": "2026-03-08",
      "subject_name": "Data Structures",
      "department": "CSE",
      "year": 3,
      "section": "A"
    }
  ]
}
```

---

## Migration Path

### Phase 1: Testing (Current)
- Old endpoints: `/api/*` (users table)
- New endpoints: `/api/v2/*` (students/faculty tables)
- Both work simultaneously

### Phase 2: After Database Migration
- Run `./run_migration.sh`
- Populate data with `populate_synthetic_data.py`
- Test new endpoints with Swagger UI: `http://localhost:8000/docs`

### Phase 3: Frontend Update
- Update frontend to use `/api/v2/*` endpoints
- Update request/response formats
- Test with real users

### Phase 4: Deprecation
- Remove old `/api/*` endpoints
- Remove old `users` table
- Keep only new schema

---

## Testing with Swagger UI

1. Start backend:
```bash
cd Prototype/backend
source venv/bin/activate
uvicorn app.main:app --reload
```

2. Open Swagger UI:
```
http://localhost:8000/docs
```

3. Test endpoints:
   - Expand "auth-v2" section
   - Try `/api/v2/auth/login` with dummy embedding
   - Copy access token
   - Click "Authorize" button (top right)
   - Paste token
   - Test other endpoints

---

## Key Differences from V1

| Feature | V1 (Old) | V2 (New) |
|---------|----------|----------|
| User table | `users` | `students` + `faculty` |
| User ID | UUID | roll_no (string) or faculty_id (int) |
| Sessions | Simple | Linked to assignments |
| Classes | Not structured | Proper class/section/year |
| Subjects | Not tracked | Full subject catalog |
| Performance | Slow (no index) | Fast (HNSW index) |

---

## Files Created

1. `app/services/student_service.py` - Student operations
2. `app/services/faculty_service.py` - Faculty operations
3. `app/services/session_service_new.py` - Session management
4. `app/services/attendance_service_new.py` - Attendance operations
5. `app/api/endpoints/auth_v2.py` - Auth endpoints
6. `app/api/endpoints/session_v2.py` - Session endpoints
7. `app/api/endpoints/attendance_v2.py` - Attendance endpoints
8. `app/main.py` - Updated (registered v2 routes)
9. `app/core/security.py` - Updated (works with both schemas)

**Total:** 9 files created/modified
