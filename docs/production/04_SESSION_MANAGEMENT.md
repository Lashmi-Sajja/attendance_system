# Session Management & Workflow

## Overview

This document explains how sessions work in the production system with class-based filtering.

---

## Faculty Workflow

### 1. Login
Faculty logs in with face scan → Receives JWT token

### 2. Start Session

**UI Flow:**
1. Faculty dashboard shows two dropdowns:
   - **Subject:** Data Structures, OS, DBMS, etc.
   - **Class:** 2-CSE-A, 2-CSE-B, 3-ECE-A, etc.
2. Faculty selects both and clicks "Start Session"

**Backend Logic:**
```python
# Verify no active session for this class/subject today
existing = db.query(ActiveSession).filter(
    ActiveSession.faculty_id == faculty_id,
    ActiveSession.subject_id == subject_id,
    ActiveSession.class_id == class_id,
    ActiveSession.session_date == today,
    ActiveSession.is_active == True
).first()

if existing:
    raise HTTPException(400, "Session already active")

# Create new session
session = ActiveSession(
    faculty_id=faculty_id,
    subject_id=subject_id,
    class_id=class_id
)
db.add(session)
db.commit()
```

### 3. Monitor Session

Faculty can see:
- Active sessions
- Number of students who marked attendance
- Real-time updates

### 4. End Session

Faculty clicks "End Session" → Session marked as inactive → No more attendance can be marked

---

## Student Workflow

### 1. Login
Student logs in with face scan → Receives JWT token (contains roll_no and class_id)

### 2. View Active Sessions

**Backend Logic:**
```python
# Get student's class_id from JWT token
student = db.query(Student).filter(Student.roll_no == roll_no).first()

# Get active sessions for student's class only
sessions = db.query(ActiveSession).filter(
    ActiveSession.class_id == student.class_id,
    ActiveSession.is_active == True
).all()
```

**UI Display:**
- If sessions exist: Show list with "Mark Attendance" button
- If no sessions: Show "No active sessions for your class"

### 3. Mark Attendance

**UI Flow:**
1. Student clicks "Mark Attendance" for a session
2. Camera opens to scan faculty face
3. Face captured → Embedding generated on client
4. Embedding sent to backend

**Backend Logic:**
```python
# 1. Verify session is active and for student's class
session = db.query(ActiveSession).filter(
    ActiveSession.session_id == session_id,
    ActiveSession.is_active == True
).first()

student = db.query(Student).filter(Student.roll_no == roll_no).first()

if session.class_id != student.class_id:
    raise HTTPException(403, "Session not for your class")

# 2. Verify faculty face
faculty = db.query(Faculty).filter(
    Faculty.faculty_id == session.faculty_id
).first()

similarity = cosine_similarity(
    faculty_face_embedding, 
    faculty.faculty_face_embedding
)

if similarity < 0.75:
    raise HTTPException(401, "Faculty not recognized")

# 3. Check if already marked
existing = db.query(Attendance).filter(
    Attendance.roll_no == roll_no,
    Attendance.session_id == session_id
).first()

if existing:
    raise HTTPException(409, "Already marked")

# 4. Mark attendance
attendance = Attendance(
    roll_no=roll_no,
    session_id=session_id,
    marked_by=session.faculty_id
)
db.add(attendance)
db.commit()
```

---

## Session States

```
┌─────────────┐
│   Created   │ ← Faculty starts session
└──────┬──────┘
       │
       ▼
┌─────────────┐
│   Active    │ ← Students can mark attendance
└──────┬──────┘
       │
       ▼
┌─────────────┐
│    Ended    │ ← Faculty ends session (no more attendance)
└─────────────┘
```

---

## Class Filtering Examples

### Example 1: Multiple Sections

**Scenario:** Dr. Smith teaches Data Structures to 2-CSE-A and 2-CSE-B

**Morning (10 AM):**
- Dr. Smith starts session for 2-CSE-A
- Only students in 2-CSE-A see this session
- Students in 2-CSE-B see "No active sessions"

**Afternoon (2 PM):**
- Dr. Smith starts session for 2-CSE-B
- Only students in 2-CSE-B see this session
- Students in 2-CSE-A see "No active sessions"

### Example 2: Same Time, Different Classes

**Scenario:** 10 AM slot

- Dr. Smith starts session for 2-CSE-A (Data Structures)
- Dr. Johnson starts session for 3-ECE-A (Networks)

**Result:**
- 2-CSE-A students see only Dr. Smith's session
- 3-ECE-A students see only Dr. Johnson's session
- No cross-visibility

---

## Validation Rules

### Faculty Starting Session

✅ **Allowed:**
- Any subject to any class
- Multiple sessions per day (different classes)

❌ **Not Allowed:**
- Same class/subject already has active session today
- Invalid class_id or subject_id

### Student Marking Attendance

✅ **Allowed:**
- Session is active
- Session is for student's class
- Faculty face matches
- Not already marked

❌ **Not Allowed:**
- Session ended
- Session for different class
- Faculty face doesn't match
- Already marked attendance

---

## Database Queries

### Get Active Sessions for Class
```sql
SELECT 
    s.session_id,
    sub.subject_name,
    s.started_at
FROM active_sessions s
JOIN subjects sub ON s.subject_id = sub.subject_id
WHERE s.class_id = ? 
  AND s.is_active = TRUE;
```

### Check Attendance Status
```sql
SELECT 1
FROM attendance
WHERE roll_no = ? 
  AND session_id = ?;
```

### Get Session Statistics
```sql
SELECT 
    COUNT(DISTINCT st.roll_no) as total_students,
    COUNT(DISTINCT a.roll_no) as present_students
FROM students st
LEFT JOIN attendance a ON a.roll_no = st.roll_no 
                       AND a.session_id = ?
WHERE st.class_id = ?;
```

---

## Performance Considerations

### For 2000+ Students

1. **Index on class_id:** Fast filtering of sessions
2. **Composite index:** (roll_no, session_id) for duplicate check
3. **Vector index:** Fast faculty face verification
4. **Caching:** Cache active sessions for 30 seconds

### Peak Load Handling

**Scenario:** Class change time (500+ students marking attendance)

**Optimizations:**
- Connection pooling (60 connections)
- Rate limiting (10 requests/min per student)
- Async processing
- Database read replicas (if needed)

---

**Version:** 1.0  
**Last Updated:** March 9, 2026
