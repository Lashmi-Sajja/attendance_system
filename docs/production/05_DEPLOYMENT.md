# Deployment Guide - College Server

## Overview

Deploy the production system on college server with locally created PostgreSQL database.

**Strategy:** Create and populate database locally → Backup → Restore on server → Deploy application

---

## Architecture

```
Local Machine                    College Server
┌─────────────┐                 ┌─────────────────┐
│ PostgreSQL  │  ─── Backup ──→ │   PostgreSQL    │
│ + Data      │                 │   + Data        │
└─────────────┘                 └─────────────────┘
                                         ↓
                                 ┌─────────────────┐
                                 │  FastAPI Backend│
                                 └─────────────────┘
                                         ↓
                                 ┌─────────────────┐
                                 │  Nginx Frontend │
                                 └─────────────────┘
```

---

## Part 1: Local Database Setup

### Step 1: Install PostgreSQL Locally

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y postgresql postgresql-contrib
```

**Windows:**
- Download from https://www.postgresql.org/download/windows/
- Install with default settings

**macOS:**
```bash
brew install postgresql
brew services start postgresql
```

### Step 2: Install pgvector Extension

**Ubuntu/Debian:**
```bash
sudo apt install -y postgresql-15-pgvector
```

**Windows/macOS:**
```bash
# Download from https://github.com/pgvector/pgvector
# Follow installation instructions
```

### Step 3: Create Local Database

```bash
# Connect to PostgreSQL
sudo -u postgres psql

# Create database
CREATE DATABASE attendance_db;
CREATE USER attendance_user WITH PASSWORD 'LocalPassword123!';
GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;
ALTER DATABASE attendance_db OWNER TO attendance_user;

# Connect to database
\c attendance_db

# Enable pgvector
CREATE EXTENSION vector;

\q
```

### Step 4: Run Schema

```bash
cd /path/to/attendance_system

# Run schema
psql -U attendance_user -d attendance_db -h localhost -f Database/schema.sql

# Add production indexes
psql -U attendance_user -d attendance_db -h localhost << EOF
-- Update active_sessions table structure
ALTER TABLE active_sessions DROP CONSTRAINT IF EXISTS unique_active_session;
ALTER TABLE active_sessions DROP COLUMN IF EXISTS assign_id;
ALTER TABLE active_sessions ADD COLUMN IF NOT EXISTS faculty_id INTEGER REFERENCES faculty(faculty_id);
ALTER TABLE active_sessions ADD COLUMN IF NOT EXISTS subject_id INTEGER REFERENCES subjects(subject_id);
ALTER TABLE active_sessions ADD COLUMN IF NOT EXISTS class_id INTEGER REFERENCES classes(class_id);
ALTER TABLE active_sessions ADD CONSTRAINT unique_active_session UNIQUE (faculty_id, subject_id, class_id, session_date);

-- Remove faculty_assignments table (not needed)
DROP TABLE IF EXISTS faculty_assignments CASCADE;

-- Add indexes
CREATE INDEX IF NOT EXISTS idx_sessions_faculty ON active_sessions(faculty_id);
CREATE INDEX IF NOT EXISTS idx_sessions_subject ON active_sessions(subject_id);
CREATE INDEX IF NOT EXISTS idx_sessions_class ON active_sessions(class_id);
CREATE INDEX IF NOT EXISTS idx_attendance_composite ON attendance(roll_no, session_id);

-- Vector indexes
CREATE INDEX IF NOT EXISTS idx_student_face_embedding_ivfflat 
ON students USING ivfflat (student_face_embedding vector_cosine_ops) 
WITH (lists = 100);

CREATE INDEX IF NOT EXISTS idx_faculty_face_embedding_ivfflat 
ON faculty USING ivfflat (faculty_face_embedding vector_cosine_ops) 
WITH (lists = 50);
EOF
```

### Step 5: Populate Data Locally

Use the scripts in `Database/` folder to populate:

```bash
cd Database

# Activate virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Populate students with face embeddings
python populate_students_deepface.py

# This will:
# - Read student photos from data/ folder
# - Generate face embeddings
# - Insert into database with class associations
```

**Data Structure:**
```
data/
├── 2025/
│   ├── 25_CSE_Photos/      # Year 1, CSE
│   ├── 25_ECE_Photos/      # Year 1, ECE
│   └── 25_EEE_Photos/      # Year 1, EEE
├── 2024/
│   ├── CSE/                # Year 2, CSE
│   └── ECE/                # Year 2, ECE
└── 2023/
    └── CSE/                # Year 3, CSE
```

### Step 6: Verify Data

```bash
# Check data
psql -U attendance_user -d attendance_db -h localhost << EOF
-- Check classes
SELECT * FROM classes;

-- Check student count
SELECT 
    CONCAT(c.year, '-', c.department, '-', c.section) as class_name,
    COUNT(s.roll_no) as student_count
FROM classes c
LEFT JOIN students s ON s.class_id = c.class_id
GROUP BY c.class_id, c.year, c.department, c.section;

-- Check subjects
SELECT * FROM subjects;

-- Check faculty
SELECT faculty_id, department FROM faculty;
EOF
```

### Step 7: Create Backup

```bash
# Create backup directory
mkdir -p backups

# Backup database with data
pg_dump -U attendance_user -d attendance_db -h localhost -F c -f backups/attendance_db_$(date +%Y%m%d).backup

# Also create SQL format for easy inspection
pg_dump -U attendance_user -d attendance_db -h localhost -f backups/attendance_db_$(date +%Y%m%d).sql

# Verify backup size
ls -lh backups/
```

---

## Part 2: Server Deployment

### Step 1: Prepare Server

```bash
# SSH into college server
ssh username@college-server-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3.10 python3.10-venv python3-pip \
    postgresql postgresql-contrib postgresql-15-pgvector \
    nginx git build-essential
```

### Step 2: Transfer Database Backup

**From local machine:**
```bash
# Transfer backup to server
scp backups/attendance_db_*.backup username@college-server-ip:/tmp/
```

### Step 3: Restore Database on Server

```bash
# On server: Create database
sudo -u postgres psql << EOF
CREATE DATABASE attendance_db;
CREATE USER attendance_user WITH PASSWORD 'ServerPassword123!';
GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;
ALTER DATABASE attendance_db OWNER TO attendance_user;
\c attendance_db
CREATE EXTENSION vector;
\q
EOF

# Restore from backup
pg_restore -U attendance_user -d attendance_db -h localhost /tmp/attendance_db_*.backup

# Verify restoration
psql -U attendance_user -d attendance_db -h localhost -c "SELECT COUNT(*) FROM students;"
psql -U attendance_user -d attendance_db -h localhost -c "SELECT COUNT(*) FROM faculty;"
```

### Step 4: Clone Repository

```bash
# Create application directory
sudo mkdir -p /opt/attendance_system
sudo chown $USER:$USER /opt/attendance_system

# Clone repository
cd /opt
git clone <your-repo-url> attendance_system
cd attendance_system
```

### Step 5: Backend Setup

```bash
# Navigate to backend
cd /opt/attendance_system/Prototype/backend

# Create virtual environment
python3.10 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

# Create .env file
cat > .env << EOF
DATABASE_URL=postgresql://attendance_user:ServerPassword123!@localhost:5432/attendance_db
JWT_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
ADMIN_KEY=$(python3 -c 'import secrets; print(secrets.token_hex(16))')
ENVIRONMENT=production
EOF

# Save credentials
cat .env | tee /opt/attendance_system/credentials.txt
```

### Step 6: Create Systemd Service

```bash
sudo nano /etc/systemd/system/attendance-backend.service
```

```ini
[Unit]
Description=Attendance System Backend
After=network.target postgresql.service

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/opt/attendance_system/Prototype/backend
Environment="PATH=/opt/attendance_system/Prototype/backend/venv/bin"
ExecStart=/opt/attendance_system/Prototype/backend/venv/bin/gunicorn app.main:app \
    -w 4 \
    -k uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 120 \
    --access-logfile /var/log/attendance/access.log \
    --error-logfile /var/log/attendance/error.log

Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
# Create log directory
sudo mkdir -p /var/log/attendance
sudo chown www-data:www-data /var/log/attendance

# Set permissions
sudo chown -R www-data:www-data /opt/attendance_system

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend
sudo systemctl status attendance-backend
```

### Step 7: Nginx Configuration

```bash
sudo nano /etc/nginx/sites-available/attendance
```

```nginx
server {
    listen 80;
    server_name attendance.college.edu;

    client_max_body_size 10M;

    # Frontend
    location / {
        root /opt/attendance_system/Prototype/frontend;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # Backend API
    location /api {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 120s;
    }

    # Health check
    location /health {
        proxy_pass http://127.0.0.1:8000;
    }

    # API docs
    location /docs {
        proxy_pass http://127.0.0.1:8000;
    }
}
```

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/attendance /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### Step 8: Update Frontend API URL

```bash
cd /opt/attendance_system/Prototype/frontend/static
nano script.js

# Change:
const API_BASE_URL = 'http://attendance.college.edu';
```

---

## Part 3: Verification

### Test Backend

```bash
# Health check
curl http://localhost:8000/health

# Get classes
curl http://localhost:8000/api/classes
```

### Test Frontend

```bash
# Access from browser
http://attendance.college.edu
```

### Test Full Workflow

1. Faculty login with face
2. Start session (select subject + class)
3. Student login with face
4. Student sees active session
5. Student marks attendance (scans faculty)
6. Faculty ends session

---

## Backup Strategy on Server

### Automated Daily Backups

```bash
# Create backup script
sudo nano /opt/attendance_system/backup.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/opt/backups/attendance"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup database
pg_dump -U attendance_user -d attendance_db -F c -f $BACKUP_DIR/db_$DATE.backup

# Keep only last 30 days
find $BACKUP_DIR -name "db_*.backup" -mtime +30 -delete

echo "Backup completed: $DATE"
```

```bash
sudo chmod +x /opt/attendance_system/backup.sh

# Add to crontab (daily at 2 AM)
sudo crontab -e
# Add: 0 2 * * * /opt/attendance_system/backup.sh
```

---

## Updating Data

### Add More Students/Faculty

**Option 1: On local machine, then transfer**
```bash
# Local: Add new data
python Database/populate_students_deepface.py

# Create incremental backup
pg_dump -U attendance_user -d attendance_db -h localhost -f backups/update_$(date +%Y%m%d).sql

# Transfer to server
scp backups/update_*.sql username@server:/tmp/

# On server: Apply update
psql -U attendance_user -d attendance_db -h localhost -f /tmp/update_*.sql
```

**Option 2: Directly on server via API**
```bash
# Use /api/admin/enroll-student endpoint
# Use /api/admin/enroll-faculty endpoint
```

---

## Monitoring

```bash
# Backend logs
sudo journalctl -u attendance-backend -f

# Nginx logs
sudo tail -f /var/log/nginx/access.log
sudo tail -f /var/log/nginx/error.log

# Database connections
psql -U attendance_user -d attendance_db -c "SELECT count(*) FROM pg_stat_activity;"

# System resources
htop
df -h
```

---

## Troubleshooting

### Database Connection Failed

```bash
# Check PostgreSQL
sudo systemctl status postgresql

# Check if database exists
psql -U attendance_user -d attendance_db -h localhost -c "\dt"

# Check connection string in .env
cat /opt/attendance_system/Prototype/backend/.env
```

### Backend Not Starting

```bash
# Check logs
sudo journalctl -u attendance-backend -n 100

# Test manually
cd /opt/attendance_system/Prototype/backend
source venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

---

**Version:** 1.0  
**Strategy:** Local DB → Server Deployment  
**Last Updated:** March 9, 2026
