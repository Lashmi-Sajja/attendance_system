# Quick Deployment Guide - Using Supabase Database

## Overview
Deploy the Attendance System using the existing Supabase database (no local PostgreSQL setup needed).

---

## Part 1: Server Prerequisites

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3 python3-pip python3-venv nginx git certbot python3-certbot-nginx curl
```

---

## Part 2: Clone and Setup Backend

### Step 1: Clone Repository
```bash
cd /home
sudo mkdir -p attendance-app
sudo chown $USER:$USER attendance-app
cd attendance-app

# Clone repository
git clone https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git .
cd Prototype/backend
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn
```

### Step 3: Configure Environment (.env file)

Create `.env` file:
```bash
nano .env
```

**Paste this (update FRONTEND_URL with your domain):**
```env
DATABASE_URL=postgresql+psycopg2://postgres:gnanikaomkarini@db.vhniclukukflfeirvkaj.supabase.co:5432/postgres
JWT_SECRET=4ea633bbbcbbe7dae2617478e83d42879ae0193d7109f6e131377f0de9750333
FRONTEND_URL=https://yourdomain.com
TEST_HOUR=10
```

**Important:** Replace `https://yourdomain.com` with your actual domain!

### Step 4: Verify Database Connection
```bash
source venv/bin/activate
python3 -c "from app.database import engine; print('Database connected!' if engine else 'Failed')"
```

### Step 5: Check Migrations (Already Applied on Supabase)
```bash
alembic current
```

Should show: `7683cb7ed722 (head)`

If not at head, run:
```bash
alembic upgrade head
```

### Step 6: Test Backend
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Test in another terminal:
```bash
curl http://localhost:8000/
# Should return: {"message":"Attendance System Backend"}
```

Press `Ctrl+C` to stop.

---

## Part 3: Setup Backend Service

### Create Systemd Service
```bash
sudo nano /etc/systemd/system/attendance-backend.service
```

**Paste this (replace YOUR_USERNAME with your username):**
```ini
[Unit]
Description=Attendance System Backend
After=network.target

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

Get your username:
```bash
whoami
```

### Start Service
```bash
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend
sudo systemctl status attendance-backend
```

Should show "active (running)".

---

## Part 4: Configure Frontend

### Step 1: Update Frontend Config
```bash
cd /home/attendance-app/Prototype/frontend
```

### Step 2: Update index.html
```bash
nano index.html
```

Find the closing `</body>` tag and add before it:
```html
<script>
// Auto-configure production API URL
if (!localStorage.getItem('server_ip')) {
    localStorage.setItem('server_ip', 'https://api.yourdomain.com');
}
</script>
```

Replace `api.yourdomain.com` with your actual API subdomain.

---

## Part 5: Nginx Configuration

### Step 1: Backend API Config
```bash
sudo nano /etc/nginx/sites-available/attendance-api
```

**Paste (replace api.yourdomain.com):**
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

### Step 2: Frontend Config
```bash
sudo nano /etc/nginx/sites-available/attendance-frontend
```

**Paste (replace yourdomain.com):**
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;
    
    root /home/attendance-app/Prototype/frontend;
    index index.html;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /static/ {
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    location = /sw.js {
        add_header Cache-Control "no-cache";
    }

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

## Part 6: SSL Certificates

```bash
# For API
sudo certbot --nginx -d api.yourdomain.com

# For Frontend
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

Select option 2 (Redirect HTTP to HTTPS).

Enable auto-renewal:
```bash
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

---

## Part 7: Update Backend CORS

```bash
nano /home/attendance-app/Prototype/backend/app/main.py
```

Update origins list:
```python
origins = [
    "https://yourdomain.com",
    "https://www.yourdomain.com",
    "http://localhost:8080",
    "http://127.0.0.1:8080",
]
```

Update .env with production URL:
```bash
nano /home/attendance-app/Prototype/backend/.env
```

Change:
```env
FRONTEND_URL=https://yourdomain.com
```

Restart backend:
```bash
sudo systemctl restart attendance-backend
```

---

## Part 8: Firewall

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

---

## Part 9: Testing

### Test Backend
```bash
curl https://api.yourdomain.com/
# Should return: {"message":"Attendance System Backend"}

curl https://api.yourdomain.com/docs
# Should load Swagger UI
```

### Test Frontend
Open: `https://yourdomain.com`

**Check:**
- [ ] Page loads
- [ ] Camera works
- [ ] Face API models load
- [ ] Login works with existing Supabase users
- [ ] PWA install prompt appears

---

## What to Send to Deployment Person

### 1. Repository URL
```
https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git
```

### 2. .env File Content
```env
DATABASE_URL=postgresql+psycopg2://postgres:gnanikaomkarini@db.vhniclukukflfeirvkaj.supabase.co:5432/postgres
JWT_SECRET=4ea633bbbcbbe7dae2617478e83d42879ae0193d7109f6e131377f0de9750333
FRONTEND_URL=https://THEIR_DOMAIN_HERE.com
TEST_HOUR=10
```

Tell them to replace `THEIR_DOMAIN_HERE.com` with their actual domain.

### 3. Domain Requirements
- Main domain: `yourdomain.com` (frontend)
- API subdomain: `api.yourdomain.com` (backend)

### 4. Server Requirements
- Ubuntu 20.04+ or Debian 11+
- 2GB RAM minimum
- Python 3.8+
- Nginx
- Internet access (for Supabase connection)

---

## Quick Copy-Paste Commands

```bash
# 1. Install dependencies
sudo apt update && sudo apt install -y python3 python3-pip python3-venv nginx git certbot python3-certbot-nginx

# 2. Clone repo
cd /home && sudo mkdir attendance-app && sudo chown $USER:$USER attendance-app
cd attendance-app
git clone https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git .

# 3. Setup backend
cd Prototype/backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt gunicorn

# 4. Create .env (then edit with nano)
cat > .env << 'EOF'
DATABASE_URL=postgresql+psycopg2://postgres:gnanikaomkarini@db.vhniclukukflfeirvkaj.supabase.co:5432/postgres
JWT_SECRET=4ea633bbbcbbe7dae2617478e83d42879ae0193d7109f6e131377f0de9750333
FRONTEND_URL=https://REPLACE_WITH_YOUR_DOMAIN.com
TEST_HOUR=10
EOF

# 5. Test backend
uvicorn app.main:app --host 0.0.0.0 --port 8000
# Press Ctrl+C after testing

# 6. Create systemd service (edit USER in the file)
sudo nano /etc/systemd/system/attendance-backend.service
# Paste the service config from above

# 7. Start service
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend

# 8. Configure Nginx
sudo nano /etc/nginx/sites-available/attendance-api
# Paste API config

sudo nano /etc/nginx/sites-available/attendance-frontend
# Paste frontend config

sudo ln -s /etc/nginx/sites-available/attendance-api /etc/nginx/sites-enabled/
sudo ln -s /etc/nginx/sites-available/attendance-frontend /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx

# 9. Get SSL
sudo certbot --nginx -d api.yourdomain.com
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com

# 10. Firewall
sudo ufw allow 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
sudo ufw enable
```

---

## Advantages of Using Supabase

✅ No local PostgreSQL setup needed
✅ Database already has all your test data
✅ Automatic backups by Supabase
✅ Can access database from anywhere
✅ pgvector extension already enabled
✅ All migrations already applied

---

## Troubleshooting

### Backend won't start
```bash
sudo journalctl -u attendance-backend -n 50
```

### Can't connect to Supabase
- Check internet connection
- Verify DATABASE_URL is correct
- Check Supabase dashboard for connection limits

### Nginx errors
```bash
sudo nginx -t
tail -f /var/log/nginx/error.log
```

---

## Final URLs

After deployment:
- **Frontend:** `https://yourdomain.com`
- **API:** `https://api.yourdomain.com`
- **API Docs:** `https://api.yourdomain.com/docs`

All data will be stored in your existing Supabase database!
