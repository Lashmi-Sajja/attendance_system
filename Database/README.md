# Attendance System Database

## Local Setup

### 1. Run the setup script:
```bash
cd Database
chmod +x setup_db.sh
./setup_db.sh
```

### 2. Apply the schema:
```bash
psql -U attendance_user -d attendance_db -h localhost -f schema.sql
```

### 3. Update backend .env file:
```
DATABASE_URL=postgresql://attendance_user:AttendanceSecure2026!@localhost:5432/attendance_db
```

## Hosting Options

### Option 1: AWS RDS (Recommended)
- Managed PostgreSQL service
- Automatic backups
- Easy scaling
- Cost: ~$15-30/month for small instance

### Option 2: Supabase
- Free tier available
- Built-in pgvector support
- Includes API and authentication
- Easy to set up

### Option 3: Neon
- Serverless PostgreSQL
- Free tier with 0.5GB storage
- Supports pgvector
- Auto-scaling

### Option 4: Railway
- Free tier available
- Simple deployment
- Supports PostgreSQL with extensions

## Database Credentials (Local)
- Database: attendance_db
- User: attendance_user
- Password: AttendanceSecure2026!
- Host: localhost
- Port: 5432

## Schema Overview

**Tables:**
1. `classes` - Department, year, section info
2. `students` - Roll number, face embedding, class
3. `faculty` - Face embedding, department
4. `subjects` - Subject names
5. `faculty_assignments` - Links faculty + subject + class
6. `attendance` - Daily attendance records
