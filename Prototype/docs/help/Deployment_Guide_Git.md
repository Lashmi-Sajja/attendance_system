# Deployment Guide - Using Git Repository

## Overview
Deploy the Attendance System to a production server using just the Git repository link.

---

## Part 1: Prerequisites on Server

### Required Software
```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install essentials
sudo apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx git certbot python3-certbot-nginx curl

# Verify installations
python3 --version  # Should be 3.8+
psql --version
nginx -v
```

---

## Part 2: Database Setup

### Step 1: Create PostgreSQL Database
```bash
sudo -u postgres psql
```

Run these SQL commands:
```sql
CREATE DATABASE attendance_db;
CREATE USER attendance_user WITH PASSWORD 'CHANGE_THIS_PASSWORD';
ALTER USER attendance_user WITH SUPERUSER;
GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;
\c attendance_db
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgvector";
\q
```

**Important:** Replace `CHANGE_THIS_PASSWORD` with a strong password!

---

## Part 3: Clone Repository and Setup Backend

### Step 1: Clone Repository
```bash
cd /home
sudo mkdir -p attendance-app
sudo chown $USER:$USER attendance-app
cd attendance-app

# Clone your repository
git clone <YOUR_REPO_URL> .
cd Prototype/backend
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

### Step 4: Configure Environment Variables

Create `.env` file:
```bash
nano .env
```

**Copy this template and fill in your values:**
```env
# Database Configuration
DATABASE_URL=postgresql://attendance_user:YOUR_DB_PASSWORD@localhost:5432/attendance_db

# JWT Secret (generate a secure random string)
JWT_SECRET=YOUR_SECURE_JWT_SECRET_KEY_HERE_MIN_32_CHARACTERS

# Frontend URL (your domain)
FRONTEND_URL=https://yourdomain.com

# Optional: For testing, set specific hour
# TEST_HOUR=10
```

**Generate secure JWT secret:**
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```
Copy the output and paste it as `JWT_SECRET` value.

### Step 5: Run Database Migrations
```bash
source venv/bin/activate
alembic upgrade head
```

You should see:
```
INFO  [alembic.runtime.migration] Running upgrade -> 7683cb7ed722, add_attendance_sessions
```

### Step 6: Test Backend Locally
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Open another terminal and test:
```bash
curl http://localhost:8000/
# Should return: {"message":"Attendance System Backend"}
```

Press `Ctrl+C` to stop.

---

## Part 4: Setup Backend as System Service

### Step 1: Create Systemd Service
```bash
sudo nano /etc/systemd/system/attendance-backend.service
```

**Paste this (update paths if needed):**
```ini
[Unit]
Description=Attendance System Backend
After=network.target postgresql.service

[Service]
Type=notify
User=YOUR_USERNAME
Group=YOUR_USERNAME
WorkingDirectory=/home/attendance-app/Prototype/backend
Environment="PATH=/home/attendance-app/Prototype/backend/venv/bin"
ExecStart=/home/attendance-app/Prototype/backend/venv/bin/gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 120
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

**Replace `YOUR_USERNAME` with your actual username:**
```bash
whoami  # This shows your username
```

### Step 2: Start Backend Service
```bash
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend
sudo systemctl status attendance-backend
```

Should show "active (running)" in green.

---

## Part 5: Configure Frontend

### Step 1: Update Frontend for Production

Navigate to frontend:
```bash
cd /home/attendance-app/Prototype/frontend
```

### Step 2: Create Production Config
```bash
nano static/config.js
```

Add:
```javascript
// Production API URL
const PRODUCTION_API_URL = 'https://api.yourdomain.com';
```

### Step 3: Update index.html
```bash
nano index.html
```

Find the `<script>` section and add before closing `</body>`:
```html
<script>
// Auto-configure for production
if (!localStorage.getItem('server_ip')) {
    localStorage.setItem('server_ip', 'https://api.yourdomain.com');
}
</script>
```

### Step 4: Update Manifest
```bash
nano manifest.json
```

Ensure it has:
```json
{
  "name": "Attendance System",
  "short_name": "Attendance",
  "start_url": "/",
  "display": "standalone",
  "background_color": "#ffffff",
  "theme_color": "#5cb85c",
  "icons": [
    {
      "src": "/static/icons/icon-192x192.png",
      "sizes": "192x192",
      "type": "image/png",
      "purpose": "any maskable"
    },
    {
      "src": "/static/icons/icon-512x512.png",
      "sizes": "512x512",
      "type": "image/png",
      "purpose": "any maskable"
    }
  ]
}
```

---

## Part 6: Nginx Configuration

### Step 1: Backend API Config
```bash
sudo nano /etc/nginx/sites-available/attendance-api
```

**Paste this (replace `api.yourdomain.com`):**
```nginx
server {
    listen 80;
    server_name api.yourdomain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### Step 2: Frontend PWA Config
```bash
sudo nano /etc/nginx/sites-available/attendance-frontend
```

**Paste this (replace `yourdomain.com`):**
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    root /home/attendance-app/Prototype/frontend;
    index index.html;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    location / {
        try_files $uri $uri/ /index.html;
    }

    # Cache static assets
    location /static/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # Service worker - no cache
    location = /sw.js {
        add_header Cache-Control "no-cache";
    }

    # Manifest - no cache
    location = /manifest.json {
        add_header Cache-Control "no-cache";
    }
}
```

### Step 3: Enable Sites
```bash
sudo ln -s /etc/nginx/sites-available/attendance-api /etc/nginx/sites-enabled/
sudo ln -s /etc/nginx/sites-available/attendance-frontend /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## Part 7: SSL Certificates

### Get Free SSL from Let's Encrypt
```bash
# For API
sudo certbot --nginx -d api.yourdomain.com

# For Frontend
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

Follow prompts and select "Redirect HTTP to HTTPS" when asked.

### Enable Auto-Renewal
```bash
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

---

## Part 8: Update Backend CORS

```bash
nano /home/attendance-app/Prototype/backend/app/main.py
```

Update the `origins` list:
```python
origins = [
    "https://yourdomain.com",
    "https://www.yourdomain.com",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]
```

Restart backend:
```bash
sudo systemctl restart attendance-backend
```

---

## Part 9: Firewall Setup

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status
```

---

## Part 10: Testing

### Test Backend
```bash
curl https://api.yourdomain.com/
# Should return: {"message":"Attendance System Backend"}

curl https://api.yourdomain.com/docs
# Should return HTML (Swagger UI)
```

### Test Frontend
Open browser: `https://yourdomain.com`

**Checklist:**
- [ ] Page loads
- [ ] No console errors
- [ ] Camera access works
- [ ] Face API models load
- [ ] Can login with face scan
- [ ] PWA install prompt appears
- [ ] Can install as app

---

## Part 11: Populate Database (Optional)

If you need to add test users:

```bash
cd /home/attendance-app/Prototype/backend
source venv/bin/activate
python3
```

In Python shell:
```python
from app.database import SessionLocal
from app.models.user import User
from app.services.face_embedding_service import generate_random_face_embedding
import uuid

db = SessionLocal()

# Create faculty
faculty = User(
    id=uuid.uuid4(),
    full_name="Dr. John Smith",
    role="faculty",
    face_embedding=generate_random_face_embedding()
)
db.add(faculty)

# Create student
student = User(
    id=uuid.uuid4(),
    full_name="Jane Doe",
    role="student",
    face_embedding=generate_random_face_embedding()
)
db.add(student)

db.commit()
print("Users created!")
exit()
```

---

## Summary - What You Need to Send

### 1. Repository URL
```
https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git
```

### 2. Environment Variables Template (.env)
```env
DATABASE_URL=postgresql://attendance_user:YOUR_DB_PASSWORD@localhost:5432/attendance_db
JWT_SECRET=GENERATE_WITH_COMMAND_BELOW
FRONTEND_URL=https://yourdomain.com
```

Generate JWT secret with:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3. Domain Requirements
- Main domain: `yourdomain.com` (for frontend)
- API subdomain: `api.yourdomain.com` (for backend)

### 4. Server Requirements
- Ubuntu 20.04+ or Debian 11+
- 2GB RAM minimum
- 20GB disk space
- Python 3.8+
- PostgreSQL 12+
- Nginx

---

## Quick Command Summary

```bash
# 1. Install dependencies
sudo apt update && sudo apt install -y python3 python3-pip python3-venv postgresql postgresql-contrib nginx git certbot python3-certbot-nginx

# 2. Setup database
sudo -u postgres psql -c "CREATE DATABASE attendance_db;"
sudo -u postgres psql -c "CREATE USER attendance_user WITH PASSWORD 'YOUR_PASSWORD';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;"
sudo -u postgres psql -d attendance_db -c "CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\";"
sudo -u postgres psql -d attendance_db -c "CREATE EXTENSION IF NOT EXISTS \"pgvector\";"

# 3. Clone and setup
cd /home && sudo mkdir attendance-app && sudo chown $USER:$USER attendance-app
cd attendance-app
git clone <REPO_URL> .
cd Prototype/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt gunicorn

# 4. Configure .env (edit with your values)
nano .env

# 5. Run migrations
alembic upgrade head

# 6. Setup systemd service (create file as shown above)
sudo nano /etc/systemd/system/attendance-backend.service
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend

# 7. Configure Nginx (create files as shown above)
sudo nano /etc/nginx/sites-available/attendance-api
sudo nano /etc/nginx/sites-available/attendance-frontend
sudo ln -s /etc/nginx/sites-available/attendance-api /etc/nginx/sites-enabled/
sudo ln -s /etc/nginx/sites-available/attendance-frontend /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# 8. Get SSL certificates
sudo certbot --nginx -d api.yourdomain.com
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# 9. Setup firewall
sudo ufw allow 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
sudo ufw enable

# 10. Test
curl https://api.yourdomain.com/
```

---

## Troubleshooting

### Backend not starting
```bash
sudo journalctl -u attendance-backend -n 50
```

### Database connection error
Check `.env` file DATABASE_URL format and password.

### Nginx errors
```bash
sudo nginx -t
tail -f /var/log/nginx/error.log
```

### SSL issues
```bash
sudo certbot certificates
sudo certbot renew --dry-run
```

---

## Access Your App

After deployment:
- **Frontend:** `https://yourdomain.com`
- **API Docs:** `https://api.yourdomain.com/docs`

Users can install the PWA on their phones/computers!
