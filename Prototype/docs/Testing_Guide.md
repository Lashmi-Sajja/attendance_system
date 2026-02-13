# Testing Guide

## Time Detection

The system uses **server time** (your local machine time) to determine the current period hour.

### Valid Class Hours:
- **9:00-10:00** → period_hour = 9
- **10:00-11:00** → period_hour = 10
- **11:00-12:00** → period_hour = 11
- **1:00-2:00 PM** → period_hour = 13
- **2:00-3:00 PM** → period_hour = 14
- **3:00-4:00 PM** → period_hour = 15

## Testing Outside Class Hours

### Option 1: Set Environment Variable (Recommended)
Add `TEST_HOUR` to your `.env` file:

```bash
TEST_HOUR=10
```

Then restart the server:
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Option 2: Change System Time
Change your system time to a valid class hour (9-11 AM or 1-3 PM).

### Option 3: Run with Environment Variable
```bash
TEST_HOUR=10 uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## Testing Different Periods

To test multiple periods in the same day:

1. Set `TEST_HOUR=9` and mark attendance
2. Change to `TEST_HOUR=10` and mark attendance again
3. Change to `TEST_HOUR=11` and mark attendance again

Each period will create a separate attendance record.

## Frontend Pages Status

All pages should work fine:
- ✅ `index.html` - Server IP setup (no changes needed)
- ✅ `login.html` - Login with face (no changes needed)
- ✅ `student_dashboard.html` - Dashboard (no changes needed)
- ✅ `faculty_dashboard.html` - Dashboard (no changes needed)
- ✅ `mark_attendance_faculty_scan.html` - Calls `/api/attendance/verify-faculty` (works)
- ✅ `mark_attendance_student_scan.html` - Calls `/api/attendance/verify-student` (works)
- ✅ `view_attendance_student.html` - Updated with period display
- ✅ `view_attendance_faculty.html` - Updated with period grouping
