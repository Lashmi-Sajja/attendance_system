# Session-Based Attendance System

## Overview
Faculty must start a session for a specific class/period before students can mark attendance. Students can only scan the specific faculty who started that session.

## Database Changes

### New Table: `attendance_sessions`
```sql
CREATE TABLE attendance_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    faculty_id UUID NOT NULL REFERENCES users(id),
    class_name TEXT NOT NULL,
    period_hour INTEGER NOT NULL CHECK (period_hour IN (9, 10, 11, 13, 14, 15)),
    session_date DATE NOT NULL,
    started_at TIMESTAMPTZ DEFAULT now(),
    is_active BOOLEAN DEFAULT true,
    ended_at TIMESTAMPTZ,
    UNIQUE(faculty_id, session_date, period_hour)
);
```

### Modify: `attendance_records`
```sql
ALTER TABLE attendance_records 
ADD COLUMN session_id UUID REFERENCES attendance_sessions(id);
```

## API Changes

### New Endpoints

**POST /api/attendance/start-session** (Faculty only)
```json
Request: {
  "class_name": "Software Engineering",
  "period_hour": 10
}
Response: {
  "session_id": "uuid",
  "message": "Session started",
  "period": "10:00-11:00"
}
```

**POST /api/attendance/end-session/{session_id}** (Faculty only)
```json
Response: {
  "message": "Session ended",
  "total_students_present": 35
}
```

**GET /api/attendance/active-session** (Student)
```json
Response: {
  "session_id": "uuid",
  "faculty_id": "uuid",
  "faculty_name": "Dr. Smith",
  "class_name": "Software Engineering",
  "period": "10:00-11:00"
}
```

### Modified Endpoints

**POST /api/attendance/verify-faculty**
- Add `session_id` to request body
- Verify against specific faculty who started the session

**POST /api/attendance/verify-student**
- Add `session_id` to request body
- Link attendance record to session

## Frontend Changes

### Faculty Dashboard
- "Start Session" form (class name + period selection)
- Show active session status
- "End Session" button
- Real-time attendance count

### Student Dashboard
- Display active session info (or "No active session")
- Enable/disable "Mark Attendance" based on session status
- Show faculty name and class details

### Attendance Flow
1. Student logs in with face scan
2. Check for active session
3. If active → scan faculty face (verify against session's faculty)
4. Attendance is automatically marked upon successful faculty verification

## Validation Rules

**Faculty can start session if:**
- No active session for same period/date
- Current time within ±30 min of period start

**Students can mark attendance if:**
- Active session exists
- Faculty face matches session's faculty
- Not already marked for this session
- Within session time window

## Benefits
- Prevents proxy attendance
- Time-bound attendance marking
- Links attendance to specific sessions
- Faculty controls attendance window
