# Attendance System - Deployment Package

## Repository
```
https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git
Branch: durga
```

## What to Send to Deployment Team

### 1. Repository Link
```
https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git
```

### 2. Environment Configuration (.env file)
Create a file named `.env` in `Prototype/backend/` with this content:

```env
DATABASE_URL=postgresql+psycopg2://postgres:gnanikaomkarini@db.vhniclukukflfeirvkaj.supabase.co:5432/postgres
JWT_SECRET=4ea633bbbcbbe7dae2617478e83d42879ae0193d7109f6e131377f0de9750333
FRONTEND_URL=https://YOUR_DOMAIN_HERE.com
TEST_HOUR=10
```

**Important:** Replace `YOUR_DOMAIN_HERE.com` with the actual domain!

### 3. Domain Requirements
You need TWO domains/subdomains:
- **Frontend:** `yourdomain.com` (main site)
- **Backend API:** `api.yourdomain.com` (API subdomain)

### 4. Deployment Guide
Follow this guide: `Prototype/docs/help/Deployment_Guide_Supabase.md`

## Quick Start Commands

```bash
# 1. Install dependencies
sudo apt update && sudo apt install -y python3 python3-pip python3-venv nginx git certbot python3-certbot-nginx

# 2. Clone repository
cd /home && sudo mkdir attendance-app && sudo chown $USER:$USER attendance-app
cd attendance-app
git clone https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git .
cd Prototype/backend

# 3. Setup Python environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt gunicorn

# 4. Create .env file
nano .env
# Paste the .env content from above

# 5. Create systemd service
sudo nano /etc/systemd/system/attendance-backend.service
# Copy content from deployment guide

# 6. Start backend
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend

# 7. Configure Nginx
# Follow steps in Deployment_Guide_Supabase.md

# 8. Get SSL certificates
sudo certbot --nginx -d api.yourdomain.com
sudo certbot --nginx -d yourdomain.com

# 9. Setup firewall
sudo ufw allow 22/tcp && sudo ufw allow 80/tcp && sudo ufw allow 443/tcp
sudo ufw enable
```

## What's Included

### Backend Features
- ✅ Session-based attendance (faculty controls when students can mark)
- ✅ Facial recognition authentication
- ✅ JWT-based security
- ✅ RESTful API with FastAPI
- ✅ Supabase PostgreSQL database (no local DB setup needed)
- ✅ Automatic migrations

### Frontend Features
- ✅ Progressive Web App (PWA) - installable on phones/computers
- ✅ Faculty dashboard with session management
- ✅ Student dashboard with active session display
- ✅ Real-time face detection using face-api.js
- ✅ Offline-capable with service worker

### New Session-Based Flow
1. Faculty logs in and starts a session (class name + period)
2. Students see active session on their dashboard
3. Students can only mark attendance when session is active
4. Students must scan the specific faculty who started the session
5. Faculty can end session and see total attendance count

## Server Requirements
- Ubuntu 20.04+ or Debian 11+
- 2GB RAM minimum
- 20GB disk space
- Python 3.8+
- Nginx
- Internet connection (for Supabase)

## Testing the Deployment

After deployment, test:

1. **Backend API:**
   ```bash
   curl https://api.yourdomain.com/
   # Should return: {"message":"Attendance System Backend"}
   ```

2. **Frontend:**
   - Open: `https://yourdomain.com`
   - Should load the login page
   - Camera should work
   - Face detection models should load
   - Can login with face scan
   - PWA install prompt should appear

3. **Session Flow:**
   - Faculty can start session
   - Student sees active session
   - Student can mark attendance
   - Faculty can end session

## Support Files

All documentation is in the repository:
- `Prototype/docs/help/Deployment_Guide_Supabase.md` - Main deployment guide
- `Prototype/TESTING_GUIDE.md` - Testing instructions
- `Prototype/IMPLEMENTATION_COMPLETE.md` - Technical details
- `Prototype/backend/.env.example` - Environment template

## Database

Using existing Supabase database:
- Host: `db.vhniclukukflfeirvkaj.supabase.co`
- Database: `postgres`
- All test data already present
- All migrations already applied
- pgvector extension enabled

## Security Notes

⚠️ **Important:**
- The .env file contains database credentials - keep it secure
- Never commit .env to version control
- Use HTTPS in production (handled by certbot)
- Firewall should only allow ports 22, 80, 443

## Final URLs

After deployment:
- **Frontend (PWA):** `https://yourdomain.com`
- **Backend API:** `https://api.yourdomain.com`
- **API Documentation:** `https://api.yourdomain.com/docs`

Users can install the PWA on their devices and use it like a native mobile app!

---

## Contact

If deployment team has questions, they can refer to the detailed guides in the repository or contact you.
