# Production Deployment Guide

## Overview
This guide covers deploying the Attendance System (Backend + PWA Frontend) to a production server.

## Prerequisites
- Linux server (Ubuntu/Debian recommended)
- Domain name or public IP address
- SSH access to server
- Python 3.8+ installed
- PostgreSQL installed
- Nginx installed (or Apache)
- SSL certificate (Let's Encrypt recommended)

---

## Part 1: Server Preparation

### 1.1 Update System
```bash
sudo apt update
sudo apt upgrade -y
```

### 1.2 Install Required Packages
```bash
# Python and pip
sudo apt install python3 python3-pip python3-venv -y

# PostgreSQL
sudo apt install postgresql postgresql-contrib -y

# Nginx
sudo apt install nginx -y

# Certbot for SSL
sudo apt install certbot python3-certbot-nginx -y

# Git (if deploying from repository)
sudo apt install git -y
```

### 1.3 Create Application User
```bash
sudo adduser attendance --disabled-password --gecos ""
sudo usermod -aG sudo attendance
```

---

## Part 2: Database Setup

### 2.1 Create PostgreSQL Database
```bash
sudo -u postgres psql
```

In PostgreSQL shell:
```sql
CREATE DATABASE attendance_db;
CREATE USER attendance_user WITH PASSWORD 'your_secure_password_here';
GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;
\c attendance_db
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgvector";
\q
```

### 2.2 Configure PostgreSQL for Remote Access (if needed)
```bash
sudo nano /etc/postgresql/14/main/postgresql.conf
```
Change: `listen_addresses = 'localhost'` to `listen_addresses = '*'`

```bash
sudo nano /etc/postgresql/14/main/pg_hba.conf
```
Add: `host    all    all    0.0.0.0/0    md5`

```bash
sudo systemctl restart postgresql
```

---

## Part 3: Backend Deployment

### 3.1 Transfer Files to Server
```bash
# On your local machine
cd /home/gnanika/Downloads/team_3_attendance_system/Prototype
scp -r backend attendance@your-server-ip:/home/attendance/
```

Or clone from repository:
```bash
ssh attendance@your-server-ip
cd /home/attendance
git clone <your-repo-url>
cd team_3_attendance_system/Prototype/backend
```

### 3.2 Create Virtual Environment
```bash
cd /home/attendance/backend
python3 -m venv venv
source venv/bin/activate
```

### 3.3 Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

### 3.4 Configure Environment Variables
```bash
nano /home/attendance/backend/.env
```

Update with production values:
```env
DATABASE_URL=postgresql://attendance_user:your_secure_password_here@localhost:5432/attendance_db
JWT_SECRET=your_very_long_random_secret_key_here_min_32_chars
FRONTEND_URL=https://yourdomain.com
```

Generate secure JWT secret:
```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

### 3.5 Update Backend Config
```bash
nano /home/attendance/backend/app/config.py
```

Ensure it reads from environment:
```python
import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET = os.getenv("JWT_SECRET")
FRONTEND_URL = os.getenv("FRONTEND_URL", "https://yourdomain.com")
```

### 3.6 Run Database Migrations
```bash
cd /home/attendance/backend
source venv/bin/activate
alembic upgrade head
```

### 3.7 Create Systemd Service for Backend
```bash
sudo nano /etc/systemd/system/attendance-backend.service
```

Add:
```ini
[Unit]
Description=Attendance System Backend
After=network.target postgresql.service

[Service]
Type=notify
User=attendance
Group=attendance
WorkingDirectory=/home/attendance/backend
Environment="PATH=/home/attendance/backend/venv/bin"
ExecStart=/home/attendance/backend/venv/bin/gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 120 \
    --access-logfile /home/attendance/backend/access.log \
    --error-logfile /home/attendance/backend/error.log
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

### 3.8 Start Backend Service
```bash
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend
sudo systemctl status attendance-backend
```

Check logs if issues:
```bash
sudo journalctl -u attendance-backend -f
```

---

## Part 4: Frontend Deployment

### 4.1 Transfer Frontend Files
```bash
# On your local machine
cd /home/gnanika/Downloads/team_3_attendance_system/Prototype
scp -r frontend attendance@your-server-ip:/home/attendance/
```

### 4.2 Update Frontend Configuration

**Update server URL in all HTML files:**

```bash
ssh attendance@your-server-ip
cd /home/attendance/frontend
```

Create a config file:
```bash
nano static/config.js
```

Add:
```javascript
const API_BASE_URL = 'https://api.yourdomain.com';
```

**Update script.js to use config:**
```bash
nano static/script.js
```

At the top, add:
```javascript
// Load API URL from config or localStorage
const getServerIp = () => {
    return localStorage.getItem('server_ip') || API_BASE_URL || 'https://api.yourdomain.com';
};
```

### 4.3 Update PWA Manifest
```bash
nano manifest.json
```

Update URLs:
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
      "type": "image/png"
    },
    {
      "src": "/static/icons/icon-512x512.png",
      "sizes": "512x512",
      "type": "image/png"
    }
  ]
}
```

### 4.4 Update Service Worker
```bash
nano sw.js
```

Update cache name and files:
```javascript
const CACHE_NAME = 'attendance-v1.0.0';
const urlsToCache = [
  '/',
  '/index.html',
  '/login.html',
  '/student_dashboard.html',
  '/faculty_dashboard.html',
  '/static/style.css',
  '/static/script.js',
  '/static/config.js',
  '/manifest.json'
];
```

### 4.5 Create Icons (if not present)
```bash
cd /home/attendance/frontend/static/icons
```

Generate icons or upload your own 192x192 and 512x512 PNG files.

---

## Part 5: Nginx Configuration

### 5.1 Create Nginx Config for Backend API
```bash
sudo nano /etc/nginx/sites-available/attendance-api
```

Add:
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
        
        # WebSocket support (if needed)
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
```

### 5.2 Create Nginx Config for Frontend PWA
```bash
sudo nano /etc/nginx/sites-available/attendance-frontend
```

Add:
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    root /home/attendance/frontend;
    index index.html;

    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    # PWA specific headers
    add_header Service-Worker-Allowed "/" always;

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
        add_header Cache-Control "no-cache, no-store, must-revalidate";
        add_header Pragma "no-cache";
        add_header Expires "0";
    }

    # Manifest - no cache
    location = /manifest.json {
        add_header Cache-Control "no-cache, no-store, must-revalidate";
    }

    # Face API models
    location /static/models/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }
}
```

### 5.3 Enable Sites
```bash
sudo ln -s /etc/nginx/sites-available/attendance-api /etc/nginx/sites-enabled/
sudo ln -s /etc/nginx/sites-available/attendance-frontend /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

---

## Part 6: SSL Certificate Setup

### 6.1 Obtain SSL Certificates
```bash
# For API subdomain
sudo certbot --nginx -d api.yourdomain.com

# For main domain
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

### 6.2 Auto-renewal Setup
```bash
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

Test renewal:
```bash
sudo certbot renew --dry-run
```

---

## Part 7: Backend CORS Update

### 7.1 Update CORS Origins
```bash
nano /home/attendance/backend/app/main.py
```

Update origins:
```python
origins = [
    "https://yourdomain.com",
    "https://www.yourdomain.com",
    "http://localhost:8080",  # Keep for local testing
    "http://127.0.0.1:8080",
]
```

### 7.2 Restart Backend
```bash
sudo systemctl restart attendance-backend
```

---

## Part 8: Frontend Final Updates

### 8.1 Update Index Page
```bash
nano /home/attendance/frontend/index.html
```

Remove or update server IP input to use production URL by default:
```html
<script>
// Auto-set production server
if (!localStorage.getItem('server_ip')) {
    localStorage.setItem('server_ip', 'https://api.yourdomain.com');
}
</script>
```

### 8.2 Set Correct Permissions
```bash
sudo chown -R attendance:attendance /home/attendance/frontend
sudo chmod -R 755 /home/attendance/frontend
```

---

## Part 9: Testing Deployment

### 9.1 Test Backend API
```bash
curl https://api.yourdomain.com/
# Should return: {"message":"Attendance System Backend"}

curl https://api.yourdomain.com/docs
# Should return Swagger UI HTML
```

### 9.2 Test Frontend
Open browser: `https://yourdomain.com`

**Check:**
- ✅ Page loads without errors
- ✅ PWA install prompt appears
- ✅ Service worker registers (check DevTools > Application > Service Workers)
- ✅ Camera access works
- ✅ Face API models load
- ✅ Login works
- ✅ API calls succeed

### 9.3 Test PWA Installation
**On Mobile:**
1. Open `https://yourdomain.com` in Chrome/Safari
2. Tap "Add to Home Screen"
3. Open app from home screen
4. Should work like native app

**On Desktop:**
1. Open `https://yourdomain.com` in Chrome
2. Click install icon in address bar
3. App opens in standalone window

---

## Part 10: Monitoring & Maintenance

### 10.1 Setup Log Rotation
```bash
sudo nano /etc/logrotate.d/attendance
```

Add:
```
/home/attendance/backend/*.log {
    daily
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 attendance attendance
    sharedscripts
    postrotate
        systemctl reload attendance-backend > /dev/null 2>&1 || true
    endscript
}
```

### 10.2 Monitor Services
```bash
# Check backend status
sudo systemctl status attendance-backend

# Check nginx status
sudo systemctl status nginx

# Check PostgreSQL status
sudo systemctl status postgresql

# View backend logs
tail -f /home/attendance/backend/error.log

# View nginx logs
tail -f /var/log/nginx/error.log
```

### 10.3 Database Backup Script
```bash
nano /home/attendance/backup_db.sh
```

Add:
```bash
#!/bin/bash
BACKUP_DIR="/home/attendance/backups"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

pg_dump -U attendance_user -h localhost attendance_db | gzip > $BACKUP_DIR/attendance_db_$DATE.sql.gz

# Keep only last 7 days
find $BACKUP_DIR -name "attendance_db_*.sql.gz" -mtime +7 -delete
```

Make executable and add to cron:
```bash
chmod +x /home/attendance/backup_db.sh
crontab -e
```

Add:
```
0 2 * * * /home/attendance/backup_db.sh
```

---

## Part 11: Firewall Configuration

### 11.1 Setup UFW
```bash
sudo ufw allow 22/tcp    # SSH
sudo ufw allow 80/tcp    # HTTP
sudo ufw allow 443/tcp   # HTTPS
sudo ufw enable
sudo ufw status
```

---

## Part 12: Performance Optimization

### 12.1 Enable Gzip in Nginx
Already included in default config, verify:
```bash
sudo nano /etc/nginx/nginx.conf
```

Ensure:
```nginx
gzip on;
gzip_vary on;
gzip_proxied any;
gzip_comp_level 6;
gzip_types text/plain text/css text/xml text/javascript application/json application/javascript application/xml+rss;
```

### 12.2 PostgreSQL Tuning
```bash
sudo nano /etc/postgresql/14/main/postgresql.conf
```

Adjust based on server RAM:
```
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
work_mem = 4MB
```

Restart:
```bash
sudo systemctl restart postgresql
```

---

## Quick Deployment Checklist

- [ ] Server prepared with all packages
- [ ] PostgreSQL database created with pgvector extension
- [ ] Backend files transferred
- [ ] Virtual environment created and dependencies installed
- [ ] .env file configured with production values
- [ ] Database migrations run
- [ ] Backend systemd service created and started
- [ ] Frontend files transferred
- [ ] Frontend config updated with production URLs
- [ ] PWA manifest and service worker updated
- [ ] Nginx configs created for API and frontend
- [ ] SSL certificates obtained and installed
- [ ] CORS origins updated in backend
- [ ] Firewall configured
- [ ] Services tested and working
- [ ] PWA installable on mobile and desktop
- [ ] Backup script configured
- [ ] Monitoring setup

---

## Troubleshooting

### Backend won't start
```bash
sudo journalctl -u attendance-backend -n 50
# Check for Python errors, missing dependencies, database connection issues
```

### Database connection fails
```bash
# Test connection
psql -U attendance_user -h localhost -d attendance_db
# Check .env DATABASE_URL format
```

### Frontend can't reach API
- Check CORS settings in backend
- Verify Nginx proxy configuration
- Check SSL certificates
- Verify firewall rules

### PWA won't install
- Ensure HTTPS is working
- Check manifest.json is accessible
- Verify service worker registers (DevTools)
- Check icons exist and are correct size

### Face detection not working
- Verify models are in `/static/models/`
- Check browser console for loading errors
- Ensure HTTPS (camera requires secure context)

---

## Production URLs

After deployment, your system will be accessible at:

- **Frontend PWA:** `https://yourdomain.com`
- **Backend API:** `https://api.yourdomain.com`
- **API Docs:** `https://api.yourdomain.com/docs`

Users can install the PWA on their devices and use it like a native app!
