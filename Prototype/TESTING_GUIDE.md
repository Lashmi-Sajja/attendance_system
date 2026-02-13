# Session-Based Attendance Testing Guide

## Prerequisites
- Backend running on port 8000
- Frontend served on port 8080
- Test faculty and student accounts in database

## Testing Steps

### 1. Faculty Starts Session

**Steps:**
1. Open browser: `http://localhost:8080`
2. Login as faculty (face scan)
3. On Faculty Dashboard, you should see "Start New Session" form
4. Enter:
   - Class Name: "Software Engineering"
   - Period: Select "10:00-11:00" (period_hour = 10)
5. Click "Start Session"

**Expected Result:**
- Success message: "Session started successfully!"
- Form disappears
- "Active Session" box appears showing:
  - Class: Software Engineering
  - Period: 10:00-11:00
  - Started time
  - "End Session" button (red)

**API Call:**
```bash
curl -X POST http://localhost:8000/api/attendance/start-session \
  -H "Authorization: Bearer <faculty_token>" \
  -H "Content-Type: application/json" \
  -d '{"class_name": "Software Engineering", "period_hour": 10}'
```

### 2. Student Checks Active Session

**Steps:**
1. Open new browser tab/window
2. Login as student (face scan)
3. On Student Dashboard, check display

**Expected Result:**
- Green box showing "Active Session":
  - Faculty: <Faculty Name>
  - Class: Software Engineering
  - Period: 10:00-11:00
- "Mark Attendance" button is enabled (not grayed out)

**API Call:**
```bash
curl http://localhost:8000/api/attendance/active-session \
  -H "Authorization: Bearer <student_token>"
```

### 3. Student Marks Attendance

**Steps:**
1. Click "Mark Attendance" button
2. Scan faculty face (the one who started the session)
3. Wait for "Faculty verified" message
4. Redirected to student self-scan page
5. Scan own face
6. Wait for success message

**Expected Result:**
- Faculty verification succeeds (validates against session's faculty)
- Student verification succeeds
- Message: "Attendance marked successfully!"
- Attendance record created with session_id

**API Calls:**
```bash
# Step 1: Verify Faculty
curl -X POST http://localhost:8000/api/attendance/verify-faculty \
  -H "Authorization: Bearer <student_token>" \
  -H "Content-Type: application/json" \
  -d '{"live_embedding": [...], "session_id": "<session_id>"}'

# Step 2: Verify Student
curl -X POST http://localhost:8000/api/attendance/verify-student \
  -H "Authorization: Bearer <student_token>" \
  -H "Content-Type: application/json" \
  -d '{"live_embedding": [...], "session_id": "<session_id>"}'
```

### 4. Multiple Students Mark Attendance

**Steps:**
1. Repeat step 3 with different student accounts
2. Each student should successfully mark attendance

**Expected Result:**
- All students can mark attendance in the same session
- Each gets unique attendance record linked to session_id

### 5. Faculty Ends Session

**Steps:**
1. Go back to Faculty Dashboard
2. Click "End Session" button (red)
3. Confirm the action

**Expected Result:**
- Success message: "Session ended! Total students present: X"
- Active session box disappears
- Start session form reappears

**API Call:**
```bash
curl -X POST http://localhost:8000/api/attendance/end-session/<session_id> \
  -H "Authorization: Bearer <faculty_token>"
```

### 6. Student Tries to Mark After Session Ends

**Steps:**
1. Go to Student Dashboard
2. Check display

**Expected Result:**
- Yellow warning box: "⚠️ No active session. Please wait for faculty to start a session."
- "Mark Attendance" button is disabled (grayed out, not clickable)

## Edge Cases to Test

### Test 1: Duplicate Session Prevention
**Steps:**
1. Faculty starts session for period 10
2. Same faculty tries to start another session for period 10

**Expected:** Error message "Session already exists for this period"

### Test 2: Wrong Faculty Scan
**Steps:**
1. Faculty A starts session
2. Student tries to scan Faculty B's face

**Expected:** "Faculty verification failed for this session"

### Test 3: No Active Session
**Steps:**
1. No faculty has started a session
2. Student tries to mark attendance

**Expected:** 
- Button disabled on dashboard
- If somehow accessed: "No active session found" error

### Test 4: Session Validation
**Steps:**
1. Faculty starts session
2. Faculty ends session
3. Student tries to mark attendance with old session_id

**Expected:** "Session is not active" error

## Database Verification

Check attendance_sessions table:
```sql
SELECT * FROM attendance_sessions ORDER BY started_at DESC LIMIT 5;
```

Check attendance_records with session_id:
```sql
SELECT ar.*, u.full_name, s.class_name 
FROM attendance_records ar
JOIN users u ON ar.student_id = u.id
LEFT JOIN attendance_sessions s ON ar.session_id = s.id
WHERE ar.attendance_date = CURRENT_DATE
ORDER BY ar.created_at DESC;
```

## Troubleshooting

### Backend Issues
- Check logs: Look for errors in terminal running uvicorn
- Verify migration: `alembic current` should show `7683cb7ed722`
- Test endpoints: Visit `http://localhost:8000/docs` for Swagger UI

### Frontend Issues
- Check browser console for JavaScript errors
- Verify sessionStorage has 'activeSessionId' after checking session
- Ensure server_ip is set in localStorage
- Check access_token is present in localStorage

### Session Not Showing
- Verify faculty successfully started session (check database)
- Check API response: Use browser DevTools Network tab
- Ensure CORS is configured correctly

## Success Criteria
✅ Faculty can start session
✅ Student sees active session info
✅ Student can only mark attendance when session active
✅ Faculty face verification validates against session's faculty
✅ Attendance records linked to session_id
✅ Faculty can end session and see count
✅ Multiple students can mark attendance in same session
✅ Duplicate sessions prevented
✅ Wrong faculty scan rejected
