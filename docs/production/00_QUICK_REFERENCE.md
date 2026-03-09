# Production Documentation - Quick Reference

## Documentation Index

1. **01_OVERVIEW.md** - System overview and architecture
2. **02_DATABASE_SCHEMA.md** - Database structure and queries
3. **03_API_ENDPOINTS.md** - All API endpoints
4. **04_SESSION_MANAGEMENT.md** - Session workflow and logic
5. **05_DEPLOYMENT.md** - Complete deployment guide

---

## Quick Start Guide

### For Development Team

**Step 1: Setup Local Database**
```bash
# Install PostgreSQL + pgvector
# Run Database/schema.sql
# Populate with Database/populate_students_deepface.py
# Create backup
```

**Step 2: Deploy to Server**
```bash
# Transfer database backup
# Restore on server
# Deploy backend (systemd)
# Configure Nginx
# Update frontend API URL
```

**Step 3: Test**
```bash
# Faculty: Login → Start session
# Student: Login → Mark attendance
```

---

## Key Changes from Prototype

| Aspect | Prototype | Production |
|--------|-----------|------------|
| Scale | 47 students | 2000+ students |
| Faculty | 2 | 100+ |
| Class Selection | None | Faculty selects when starting session |
| Session Filtering | None | Students see only their class sessions |
| Faculty Assignments | Not tracked | Not needed - faculty selects freely |
| Database | Simple | Optimized with indexes |
| Deployment | Cloud (Render/Netlify) | College server |

---

## Database Schema Summary

### Core Tables

1. **classes** - Year-Department-Section (e.g., 2-CSE-A)
2. **students** - Roll number, face embedding, class_id
3. **faculty** - Face embedding, department
4. **subjects** - Subject names
5. **active_sessions** - faculty_id, subject_id, class_id, is_active
6. **attendance** - roll_no, session_id, marked_at

### Key Relationships

```
classes → students
classes → active_sessions
faculty → active_sessions
subjects → active_sessions
active_sessions → attendance
students → attendance
```

---

## API Endpoints Summary

### Authentication
- `POST /api/auth/login-with-face` - Login for all users

### Faculty
- `POST /api/faculty/start-session` - Start session (select subject + class)
- `POST /api/faculty/end-session/{id}` - End session
- `GET /api/faculty/active-sessions` - View active sessions

### Student
- `GET /api/student/active-sessions` - View sessions for their class
- `POST /api/student/mark-attendance` - Mark attendance (scan faculty)
- `GET /api/student/attendance-summary` - View attendance history

### Common
- `GET /api/classes` - Get all classes
- `GET /api/subjects` - Get all subjects
- `GET /health` - Health check

---

## Workflow Summary

### Faculty Workflow
1. Login with face scan
2. Select subject from dropdown
3. Select class from dropdown (e.g., 2-CSE-A)
4. Click "Start Session"
5. Monitor attendance
6. Click "End Session"

### Student Workflow
1. Login with face scan
2. View active sessions (filtered by their class)
3. Click "Mark Attendance"
4. Scan faculty's face
5. Attendance marked automatically

---

## Deployment Checklist

### Local Setup
- [ ] PostgreSQL installed with pgvector
- [ ] Database schema applied
- [ ] Classes populated
- [ ] Subjects populated
- [ ] Students enrolled with face embeddings
- [ ] Faculty enrolled with face embeddings
- [ ] Database backup created

### Server Setup
- [ ] Server access configured
- [ ] PostgreSQL installed
- [ ] Database restored from backup
- [ ] Backend deployed (systemd service)
- [ ] Nginx configured
- [ ] Frontend API URL updated
- [ ] SSL certificate installed (optional)
- [ ] Automated backups configured

### Testing
- [ ] Health check passes
- [ ] Faculty can login
- [ ] Faculty can start session
- [ ] Student can login
- [ ] Student sees only their class sessions
- [ ] Student can mark attendance
- [ ] Faculty can end session
- [ ] Attendance records saved correctly

---

## Performance Targets

| Metric | Target |
|--------|--------|
| Face Login | <500ms |
| Faculty Verification | <300ms |
| Session Query | <100ms |
| Attendance Marking | <200ms |
| Concurrent Users | 200+ |
| Peak Load | 500+ requests/min |

---

## Monitoring Commands

```bash
# Backend status
sudo systemctl status attendance-backend

# View logs
sudo journalctl -u attendance-backend -f
sudo tail -f /var/log/attendance/error.log

# Database connections
psql -U attendance_user -d attendance_db -c "SELECT count(*) FROM pg_stat_activity;"

# System resources
htop
df -h
free -h
```

---

## Common Issues & Solutions

### Issue: Backend won't start
```bash
# Check logs
sudo journalctl -u attendance-backend -n 50

# Test manually
cd /opt/attendance_system/Prototype/backend
source venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Issue: Database connection failed
```bash
# Check PostgreSQL
sudo systemctl status postgresql

# Test connection
psql -U attendance_user -d attendance_db -h localhost

# Check .env file
cat /opt/attendance_system/Prototype/backend/.env
```

### Issue: Students can't see sessions
- Verify student's class_id matches session's class_id
- Check if session is active
- Check API response in browser console

### Issue: Face recognition not working
- Check if face embeddings exist in database
- Verify similarity threshold (default: 0.75)
- Check if pgvector indexes are created

---

## Support Contacts

- **Database Issues:** DBA team
- **Server Issues:** IT infrastructure team
- **Application Issues:** Development team
- **User Issues:** Help desk

---

## Next Steps

1. **Phase 1:** Deploy with current batch (Year 2, 3, 4)
2. **Phase 2:** Add new batch (Year 1) at start of semester
3. **Phase 3:** Monitor and optimize based on usage
4. **Phase 4:** Add features (reports, analytics, notifications)

---

**Documentation Version:** 1.0  
**Target Scale:** 2000+ students, 100+ faculty  
**Last Updated:** March 9, 2026  
**Status:** Ready for deployment
