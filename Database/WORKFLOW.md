# Active Session-Based Attendance Workflow

## Database Structure

The system uses 7 tables:
1. **classes** - Department, year, section info
2. **students** - Roll number, face embedding, class
3. **faculty** - Face embedding, department
4. **subjects** - Subject names
5. **faculty_assignments** - Links faculty + subject + class
6. **active_sessions** - Controls when attendance can be marked
7. **attendance** - Records student attendance per session

---

## Workflow

### 1. Faculty Starts Session

Faculty starts a session for their assignment:

```sql
-- Create active session
INSERT INTO active_sessions (assign_id, is_active)
VALUES (10, TRUE)
RETURNING session_id;

-- Increment total sessions count
UPDATE faculty_assignments
SET total_sessions = total_sessions + 1
WHERE assign_id = 10;
```

**Frontend:** Faculty scans their face → backend verifies against `faculty.faculty_face_embedding`

---

### 2. Student Views Active Session

Students can see active sessions for their class:

```sql
-- Check if there's an active session for their class
SELECT s.session_id, fa.subject_id, sub.subject_name, f.faculty_id
FROM active_sessions s
JOIN faculty_assignments fa ON s.assign_id = fa.assign_id
JOIN subjects sub ON fa.subject_id = sub.subject_id
JOIN faculty f ON fa.faculty_id = f.faculty_id
JOIN students st ON st.class_id = fa.class_id
WHERE st.roll_no = '22CS101' 
  AND s.is_active = TRUE
  AND s.session_date = CURRENT_DATE;
```

**Frontend:** "Mark Attendance" button is only enabled when session is active

---

### 3. Student Marks Attendance

**Step 1:** Student scans faculty face
```sql
-- Verify faculty using vector similarity
SELECT faculty_id 
FROM faculty 
ORDER BY faculty_face_embedding <-> '[student_scanned_embedding]' 
LIMIT 1;
```

**Step 2:** Student scans their own face
```sql
-- Identify student using vector similarity
SELECT roll_no 
FROM students 
ORDER BY student_face_embedding <-> '[student_scanned_embedding]' 
LIMIT 1;
```

**Step 3:** Mark attendance (only if session is active)
```sql
INSERT INTO attendance (roll_no, session_id)
VALUES ('22CS101', 15);
```

---

### 4. Faculty Ends Session

Faculty ends the session:

```sql
UPDATE active_sessions
SET is_active = FALSE, ended_at = NOW()
WHERE session_id = 15;
```

After this, students can no longer mark attendance for this session.

---

### 5. Calculate Attendance Percentage

```sql
SELECT 
    s.roll_no,
    COUNT(a.attendance_id) AS attended,
    fa.total_sessions,
    (COUNT(a.attendance_id) * 100.0 / fa.total_sessions) AS percentage
FROM students s
JOIN faculty_assignments fa ON s.class_id = fa.class_id
LEFT JOIN active_sessions sess ON sess.assign_id = fa.assign_id
LEFT JOIN attendance a ON a.session_id = sess.session_id AND a.roll_no = s.roll_no
WHERE s.roll_no = '22CS101' AND fa.subject_id = 1
GROUP BY s.roll_no, fa.total_sessions;
```

---

## Key Features

✅ **Session Control** - Students can only mark attendance during active sessions

✅ **Face Verification** - Two-step verification (faculty + student)

✅ **One Attendance Per Session** - Unique constraint prevents duplicate marking

✅ **Automatic Tracking** - Total sessions incremented when faculty starts session

✅ **Real-time** - Students see active sessions immediately

---

## Example Scenario

**9:00 AM** - Faculty starts DBMS session for CSE 2A
- `active_sessions` record created with `is_active = TRUE`
- `faculty_assignments.total_sessions` incremented

**9:05 AM** - Student 22CS101 opens app
- Sees "DBMS - Active Session" 
- "Mark Attendance" button is enabled

**9:10 AM** - Student marks attendance
- Scans faculty face → verified
- Scans own face → verified
- Attendance recorded in `attendance` table

**10:00 AM** - Faculty ends session
- `active_sessions.is_active` set to `FALSE`
- Students can no longer mark attendance

**Later** - View attendance report
- Student attended 1 out of 1 session = 100%
