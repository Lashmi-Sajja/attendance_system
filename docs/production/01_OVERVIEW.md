# Production Attendance System - Overview

## System Scale

**Target Users:**
- 2000+ Students
- 100+ Faculty Members
- Multiple Departments, Years, and Sections

## Core Workflow

The system maintains the same session-based attendance model as the prototype, with enhanced class/section filtering:

1. **Faculty Login** - Faculty member logs in using facial recognition
2. **Start Session** - Faculty selects:
   - Subject
   - Class (e.g., 2-CSE-A: Year 2, CSE Department, Section A)
   - Period/Hour
3. **Student Login** - Student logs in using facial recognition
4. **Student View** - Students see active sessions **only for their class/section**
5. **Faculty Verification** - Student scans faculty's face to mark attendance
6. **Attendance Marked** - Attendance automatically recorded for that student in that session
7. **End Session** - Faculty ends the session

## Key Differences from Prototype

| Feature | Prototype | Production |
|---------|-----------|------------|
| Students | 47 (single group) | 2000+ (multiple classes) |
| Faculty | 2 | 100+ |
| Class Selection | Not required | Faculty selects when starting session |
| Session Filtering | All students see all sessions | Students only see their class sessions |
| Faculty Assignments | Not tracked | Not needed - faculty selects |
| Database | Simple schema | With class hierarchy |
| Performance | Basic queries | Optimized with indexes |

## Class Structure

**Format:** `{Year}-{Department}-{Section}`

**Examples:**
- `1-CSE-A` - First year, CSE, Section A
- `2-ECE-B` - Second year, ECE, Section B
- `3-AIML-C` - Third year, AI/ML, Section C
- `4-EEE-A` - Fourth year, EEE, Section A

**Components:**
- **Year:** 1, 2, 3, 4
- **Department:** CSE, ECE, EEE, AIML, IT, MECH, CIVIL, etc.
- **Section:** A, B, C, D, etc.

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Client (Browser)                      │
│  ┌────────────────────────────────────────────────────┐ │
│  │         PWA (HTML/CSS/JS + face-api.js)            │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                          │ HTTPS/REST
                          ▼
┌─────────────────────────────────────────────────────────┐
│              Backend (FastAPI - Python)                  │
│  ┌────────────────────────────────────────────────────┐ │
│  │  • Authentication (JWT)                            │ │
│  │  • Session Management (with class filtering)       │ │
│  │  • Face Recognition (pgvector)                     │ │
│  │  • Attendance Recording                            │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
                          │ SQL
                          ▼
┌─────────────────────────────────────────────────────────┐
│         Database (PostgreSQL + pgvector)                 │
│  ┌────────────────────────────────────────────────────┐ │
│  │  • classes (year, dept, section)                   │ │
│  │  • students (roll_no, class_id, embedding)         │ │
│  │  • faculty (dept, embedding)                       │ │
│  │  • subjects                                        │ │
│  │  • faculty_assignments (faculty-subject-class)     │ │
│  │  • active_sessions (with class_id)                 │ │
│  │  • attendance (student-session link)               │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────┘
```

## Session Filtering Logic

**When Faculty Starts Session:**
```
Faculty selects: Subject="Data Structures", Class="2-CSE-A", Period=2
→ Session created with class_id for "2-CSE-A"
```

**When Student Views Dashboard:**
```
Student (roll_no="22CS001", class="2-CSE-A") logs in
→ Query: Get active sessions WHERE class_id = student.class_id
→ Student sees only sessions for "2-CSE-A"
```

**When Student Marks Attendance:**
```
Student scans faculty face
→ Verify: Faculty matches session.faculty_id
→ Verify: Student.class_id matches session.class_id
→ Mark attendance
```

## Performance Targets

| Metric | Target |
|--------|--------|
| Face Login | <500ms |
| Faculty Verification | <300ms |
| Session Query (filtered) | <100ms |
| Attendance Marking | <200ms |
| Concurrent Users | 200+ |
| Peak Load (class change) | 500+ requests/min |

## Technology Stack

- **Backend:** FastAPI (Python 3.10+)
- **Database:** PostgreSQL 15+ with pgvector extension
- **ORM:** SQLAlchemy 2.0
- **Migrations:** Alembic
- **Frontend:** HTML/CSS/JavaScript (PWA)
- **Face Recognition:** face-api.js (client-side)
- **Authentication:** JWT tokens
- **Hosting:** 
  - Backend: Render (Standard plan)
  - Database: Supabase (Pro plan)
  - Frontend: Netlify (Free tier)

## Documentation Structure

1. **01_OVERVIEW.md** - This file
2. **02_DATABASE_SCHEMA.md** - Complete schema with class hierarchy
3. **03_API_ENDPOINTS.md** - All API endpoints with class filtering
4. **04_SESSION_MANAGEMENT.md** - Session creation and filtering logic
5. **05_DEPLOYMENT.md** - Production deployment guide
6. **06_MIGRATION.md** - Migrating from prototype to production
7. **07_PERFORMANCE.md** - Optimization strategies
8. **08_TESTING.md** - Testing scenarios for 2000+ users

## Quick Start

For immediate implementation:

1. Review database schema (02_DATABASE_SCHEMA.md)
2. Understand API changes (03_API_ENDPOINTS.md)
3. Implement session filtering (04_SESSION_MANAGEMENT.md)
4. Deploy to production (05_DEPLOYMENT.md)

---

**Version:** 1.0  
**Target Scale:** 2000+ students, 100+ faculty  
**Last Updated:** March 9, 2026
