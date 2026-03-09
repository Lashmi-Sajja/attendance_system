# Production System Documentation

Complete documentation for deploying and managing the Attendance System for 2000+ students and 100+ faculty.

---

## 📚 Documentation Files

| File | Description |
|------|-------------|
| **00_QUICK_REFERENCE.md** | Quick start guide and cheat sheet |
| **01_OVERVIEW.md** | System architecture and workflow |
| **02_DATABASE_SCHEMA.md** | Database structure, queries, and relationships |
| **03_API_ENDPOINTS.md** | Complete API documentation |
| **04_SESSION_MANAGEMENT.md** | Session workflow and filtering logic |
| **05_DEPLOYMENT.md** | Step-by-step deployment guide |

---

## 🚀 Quick Start

### For First-Time Setup

1. Read **00_QUICK_REFERENCE.md** for overview
2. Follow **05_DEPLOYMENT.md** for deployment
3. Refer to **02_DATABASE_SCHEMA.md** for data structure
4. Use **03_API_ENDPOINTS.md** for API integration

### For Developers

1. **01_OVERVIEW.md** - Understand architecture
2. **04_SESSION_MANAGEMENT.md** - Understand workflow
3. **03_API_ENDPOINTS.md** - API reference

### For System Admins

1. **05_DEPLOYMENT.md** - Deployment and maintenance
2. **02_DATABASE_SCHEMA.md** - Database management

---

## 🎯 Key Features

- **Scale:** 2000+ students, 100+ faculty
- **Class Filtering:** Students see only their class sessions
- **Flexible:** Faculty can teach any subject to any class
- **No Timetable:** Faculty selects class when starting session
- **Face Recognition:** Client-side processing for privacy
- **Session-Based:** Faculty controls attendance window

---

## 📋 System Requirements

### Server
- Ubuntu 20.04+ / CentOS 8+
- 4 CPU cores
- 8 GB RAM
- 50 GB SSD
- Static IP

### Software
- Python 3.10+
- PostgreSQL 15+ with pgvector
- Nginx
- Git

---

## 🔄 Workflow Summary

### Faculty
1. Login → Select Subject + Class → Start Session → Monitor → End Session

### Student
1. Login → View Active Sessions (filtered by class) → Scan Faculty Face → Attendance Marked

---

## 📊 Database Schema

```
classes (Year-Dept-Section)
  ↓
students (with face embeddings)
  ↓
attendance records

faculty (with face embeddings)
  ↓
active_sessions (faculty + subject + class)
  ↓
attendance records
```

---

## 🔗 Key Relationships

- Each student belongs to one class
- Each session is for one class
- Students see only sessions for their class
- Faculty can start sessions for any class
- No pre-assignment of faculty to classes needed

---

## 📈 Performance Targets

- Face Login: <500ms
- Faculty Verification: <300ms
- Session Query: <100ms
- Attendance Marking: <200ms
- Concurrent Users: 200+

---

## 🛠️ Deployment Strategy

1. **Local:** Create and populate PostgreSQL database
2. **Backup:** Export database with all data
3. **Server:** Restore database on college server
4. **Deploy:** Backend (systemd) + Frontend (Nginx)
5. **Test:** Complete workflow verification

---

## 📞 Support

For issues or questions:
- Check **00_QUICK_REFERENCE.md** for common solutions
- Review relevant documentation file
- Contact development team

---

## 📝 Version History

- **v1.0** (March 9, 2026) - Initial production documentation
  - Complete deployment guide
  - Database schema without faculty_assignments
  - Class-based session filtering
  - College server deployment strategy

---

## 🔐 Security Notes

- JWT tokens for authentication
- Face embeddings stored securely
- Client-side face processing
- HTTPS recommended
- Regular database backups
- Secure admin keys

---

## 📦 What's Included

- Complete database schema
- API endpoint specifications
- Deployment scripts
- Monitoring commands
- Backup strategies
- Troubleshooting guides

---

**Status:** ✅ Ready for Production  
**Target Scale:** 2000+ students, 100+ faculty  
**Last Updated:** March 9, 2026
