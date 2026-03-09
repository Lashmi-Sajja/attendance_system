# Production API Endpoints

## Overview

API endpoints for production system with 2000+ students and 100+ faculty. Faculty can select any subject and class when starting a session.

## Base URL

```
Production: https://your-backend.onrender.com
Local: http://localhost:8000
```

---

## 1. Authentication

### POST /api/auth/login-with-face

**Description:** Login for students and faculty using face recognition

**Request:**
```json
{
  "face_embedding": [0.1, 0.2, ...] // 128 floats
}
```

**Response (200):**
```json
{
  "access_token": "eyJ0eXAi...",
  "token_type": "bearer",
  "user": {
    "id": "faculty_id or roll_no",
    "role": "faculty" | "student",
    "class_id": 5  // Only for students
  }
}
```

---

## 2. Faculty Endpoints

### POST /api/faculty/start-session

**Auth:** Required (role=faculty)

**Request:**
```json
{
  "subject_id": 5,
  "class_id": 1
}
```

**Response (200):**
```json
{
  "session_id": 456,
  "message": "Session started for 2-CSE-A",
  "class_name": "2-CSE-A",
  "subject_name": "Data Structures",
  "started_at": "2026-03-09T10:00:00Z"
}
```

**Errors:**
- `400`: Session already active for this class/subject today
- `404`: Subject or class not found

### POST /api/faculty/end-session/{session_id}

**Auth:** Required (role=faculty)

**Response (200):**
```json
{
  "message": "Session ended",
  "total_students_present": 45,
  "ended_at": "2026-03-09T11:00:00Z"
}
```

### GET /api/faculty/active-sessions

**Auth:** Required (role=faculty)

**Response (200):**
```json
[
  {
    "session_id": 456,
    "class_name": "2-CSE-A",
    "subject_name": "Data Structures",
    "started_at": "2026-03-09T10:00:00Z",
    "students_present": 42
  }
]
```

### GET /api/faculty/session-report/{session_id}

**Auth:** Required (role=faculty)

**Response (200):**
```json
{
  "session_id": 456,
  "class_name": "2-CSE-A",
  "subject_name": "Data Structures",
  "total_students": 60,
  "present": 45,
  "absent": 15,
  "attendance_list": [
    {
      "roll_no": "24CSE001",
      "marked_at": "2026-03-09T10:15:00Z"
    }
  ]
}
```

---

## 3. Student Endpoints

### GET /api/student/active-sessions

**Auth:** Required (role=student)

**Response (200):**
```json
[
  {
    "session_id": 456,
    "subject_name": "Data Structures",
    "faculty_id": 1,
    "started_at": "2026-03-09T10:00:00Z",
    "already_marked": false
  }
]
```

### POST /api/student/mark-attendance

**Auth:** Required (role=student)

**Request:**
```json
{
  "session_id": 456,
  "faculty_face_embedding": [0.1, 0.2, ...]
}
```

**Response (200):**
```json
{
  "message": "Attendance marked successfully",
  "attendance_id": 789,
  "marked_at": "2026-03-09T10:15:00Z"
}
```

**Errors:**
- `401`: Faculty face not recognized
- `403`: Session not for your class or not active
- `409`: Attendance already marked

### GET /api/student/attendance-summary

**Auth:** Required (role=student)

**Response (200):**
```json
{
  "overall": {
    "total_sessions": 50,
    "attended": 45,
    "percentage": 90.0
  },
  "by_subject": [
    {
      "subject_name": "Data Structures",
      "total": 20,
      "attended": 18,
      "percentage": 90.0
    }
  ]
}
```

---

## 4. Common Endpoints

### GET /api/classes

**Auth:** Required

**Response (200):**
```json
[
  {
    "class_id": 1,
    "class_name": "2-CSE-A",
    "year": 2,
    "department": "CSE",
    "section": "A"
  }
]
```

### GET /api/subjects

**Auth:** Required

**Response (200):**
```json
[
  {
    "subject_id": 5,
    "subject_name": "Data Structures"
  }
]
```

### GET /health

**Auth:** None

**Response (200):**
```json
{
  "status": "healthy",
  "timestamp": "2026-03-09T10:00:00Z"
}
```

---

## 5. Admin Endpoints

### POST /api/admin/enroll-student

**Auth:** Admin key

**Request (multipart/form-data):**
```
roll_no: "24CSE045"
class_id: 5
image: [file]
admin_key: "your-key"
```

**Response (201):**
```json
{
  "roll_no": "24CSE045",
  "class_id": 5,
  "message": "Student enrolled"
}
```

### POST /api/admin/enroll-faculty

**Auth:** Admin key

**Request (multipart/form-data):**
```
department: "CSE"
image: [file]
admin_key: "your-key"
```

**Response (201):**
```json
{
  "faculty_id": 1,
  "department": "CSE",
  "message": "Faculty enrolled"
}
```

---

## Rate Limiting

- Login: 5/minute per IP
- Mark Attendance: 10/minute per user
- Other: 60/minute per user

---

**Version:** 1.0  
**Last Updated:** March 9, 2026
