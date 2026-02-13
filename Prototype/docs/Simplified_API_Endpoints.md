# Simplified API Endpoints for Prototype

## Database Schema Changes
- **Removed tables**: `classes`, `timetable`, `faculty`, `students`, `departments`, `sections`
- **Kept tables**: `users`, `attendance_records`
- **attendance_records** fields: `id`, `student_id`, `attendance_date`, `period_hour`, `status`, `created_at`
- **Unique constraint**: `(student_id, attendance_date, period_hour)` - one attendance per student per hour

## Period Hours
Attendance is tracked per hour:
- **9-10 AM**: period_hour = 9
- **10-11 AM**: period_hour = 10
- **11-12 PM**: period_hour = 11
- **1-2 PM**: period_hour = 13
- **2-3 PM**: period_hour = 14
- **3-4 PM**: period_hour = 15

The system automatically determines the current period based on the time of verification.

## API Endpoints

### Authentication
- `POST /api/auth/login-with-face` - Login with facial scan (unchanged)

### Attendance Endpoints

#### 1. Verify Faculty (Step 1)
**Endpoint**: `POST /api/attendance/verify-faculty`

**Request Body**:
```json
{
  "live_embedding": [128 float values]
}
```

**Logic**: 
- Checks if the embedding matches ANY faculty user (role="faculty")
- No timetable/class checking needed

**Response**:
```json
{
  "message": "Faculty verified successfully! Proceed to self-scan.",
  "faculty_name": "Dr. John Doe"
}
```

#### 2. Verify Student (Step 2)
**Endpoint**: `POST /api/attendance/verify-student`

**Request Body**:
```json
{
  "live_embedding": [128 float values]
}
```

**Logic**:
- Verifies the embedding matches the logged-in student
- Determines current period hour based on time
- Marks attendance for today's date and current hour
- Prevents duplicate attendance for the same day and hour

**Response**:
```json
{
  "message": "Attendance marked successfully!",
  "student_name": "Jane Smith",
  "attendance_date": "2026-02-10",
  "period": "11:00-12:00",
  "status": "present"
}
```

**Error Response** (if outside class hours):
```json
{
  "detail": "No active class period at this time"
}
```

#### 3. Get Student Attendance History
**Endpoint**: `GET /api/attendance/student/me`

**Response**:
```json
{
  "student_name": "Jane Smith",
  "records": [
    {
      "date": "2026-02-10",
      "period": "9:00-10:00",
      "status": "present",
      "created_at": "2026-02-10T09:30:00+05:30"
    },
    {
      "date": "2026-02-10",
      "period": "10:00-11:00",
      "status": "present",
      "created_at": "2026-02-10T10:15:00+05:30"
    }
  ]
}
```

#### 4. Get Attendance for Date (Faculty View)
**Endpoint**: `GET /api/attendance/faculty/view?attendance_date=2026-02-10`

**Query Parameters**:
- `attendance_date` (required): Date in YYYY-MM-DD format

**Response**:
```json
{
  "date": "2026-02-10",
  "total_present": 90,
  "records": [
    {
      "student_name": "Jane Smith",
      "period": "9:00-10:00",
      "status": "present",
      "marked_at": "2026-02-10T09:30:00+05:30"
    },
    {
      "student_name": "Jane Smith",
      "period": "10:00-11:00",
      "status": "present",
      "marked_at": "2026-02-10T10:15:00+05:30"
    }
  ]
}
```

## Key Features

1. **Hour-based tracking**: Students can mark attendance for each hour separately
2. **Automatic period detection**: System determines the current period based on verification time
3. **Duplicate prevention**: Cannot mark attendance twice for the same hour
4. **Time validation**: Only allows marking during valid class hours (9-12, 13-16)

## Migration

Run the migrations to update the database:
```bash
cd backend
alembic upgrade head
```
