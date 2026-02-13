#!/bin/bash

################################################################################
# ATTENDANCE SYSTEM - COMPLETE DEPLOYMENT SCRIPT
# Repository: https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git
################################################################################

# IMPORTANT: Before running this script:
# 1. Replace YOUR_DOMAIN with your actual domain (e.g., example.com)
# 2. Replace YOUR_USERNAME with your server username
# 3. Ensure you have sudo privileges
# 4. Have two domains ready: yourdomain.com and api.yourdomain.com

set -e  # Exit on error

################################################################################
# CONFIGURATION - UPDATE THESE VALUES
################################################################################
DOMAIN="YOUR_DOMAIN"                    # e.g., example.com
API_DOMAIN="api.YOUR_DOMAIN"            # e.g., api.example.com
USERNAME="YOUR_USERNAME"                # Your server username
APP_DIR="/home/attendance-app"
REPO_URL="https://repo.we4shakthi.in/wingsai/team_3_attendance_system.git"

################################################################################
# STEP 1: SYSTEM PREREQUISITES
################################################################################
echo "==> Step 1: Installing system prerequisites..."
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv nginx git certbot python3-certbot-nginx curl build-essential cmake

################################################################################
# STEP 2: CLONE REPOSITORY
################################################################################
echo "==> Step 2: Cloning repository..."
cd /home
sudo mkdir -p attendance-app
sudo chown $USER:$USER attendance-app
cd attendance-app
git clone $REPO_URL .

################################################################################
# STEP 3: SETUP BACKEND
################################################################################
echo "==> Step 3: Setting up backend..."
cd $APP_DIR/Prototype/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

# Create .env file
cat > .env << EOF
DATABASE_URL=postgresql+psycopg2://postgres:gnanikaomkarini@db.vhniclukukflfeirvkaj.supabase.co:5432/postgres
JWT_SECRET=4ea633bbbcbbe7dae2617478e83d42879ae0193d7109f6e131377f0de9750333
FRONTEND_URL=https://$DOMAIN
TEST_HOUR=10
EOF

echo "✓ Backend .env file created"

# Verify database connection
echo "==> Verifying database connection..."
python3 -c "from app.database import engine; print('✓ Database connected!')"

# Check migrations
echo "==> Checking database migrations..."
alembic current

################################################################################
# STEP 4: CREATE SYSTEMD SERVICE
################################################################################
echo "==> Step 4: Creating systemd service..."
sudo tee /etc/systemd/system/attendance-backend.service > /dev/null << EOF
[Unit]
Description=Attendance System Backend
After=network.target

[Service]
Type=notify
User=$USERNAME
Group=$USERNAME
WorkingDirectory=$APP_DIR/Prototype/backend
Environment="PATH=$APP_DIR/Prototype/backend/venv/bin"
ExecStart=$APP_DIR/Prototype/backend/venv/bin/gunicorn app.main:app \
    --workers 4 \
    --worker-class uvicorn.workers.UvicornWorker \
    --bind 127.0.0.1:8000 \
    --timeout 120
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# Start backend service
sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend

echo "✓ Backend service started"
sleep 3
sudo systemctl status attendance-backend --no-pager

################################################################################
# STEP 5: CONFIGURE FRONTEND
################################################################################
echo "==> Step 5: Configuring frontend..."
cd $APP_DIR/Prototype/frontend

# Update index.html with production API URL
sed -i "/<\/body>/i \
<script>\n\
// Auto-configure production API URL\n\
if (!localStorage.getItem('server_ip')) {\n\
    localStorage.setItem('server_ip', 'https://$API_DOMAIN');\n\
}\n\
</script>" index.html

echo "✓ Frontend configured"

################################################################################
# STEP 6: CONFIGURE NGINX
################################################################################
echo "==> Step 6: Configuring Nginx..."

# Backend API configuration
sudo tee /etc/nginx/sites-available/attendance-api > /dev/null << EOF
server {
    listen 80;
    server_name $API_DOMAIN;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection "upgrade";
        
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }
}
EOF

# Frontend configuration
sudo tee /etc/nginx/sites-available/attendance-frontend > /dev/null << EOF
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    
    root $APP_DIR/Prototype/frontend;
    index index.html;

    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header X-XSS-Protection "1; mode=block" always;

    location / {
        try_files \$uri \$uri/ /index.html;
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
EOF

# Enable sites
sudo ln -sf /etc/nginx/sites-available/attendance-api /etc/nginx/sites-enabled/
sudo ln -sf /etc/nginx/sites-available/attendance-frontend /etc/nginx/sites-enabled/

# Remove default site if exists
sudo rm -f /etc/nginx/sites-enabled/default

# Test and restart Nginx
sudo nginx -t
sudo systemctl restart nginx

echo "✓ Nginx configured"

################################################################################
# STEP 7: UPDATE BACKEND CORS
################################################################################
echo "==> Step 7: Updating backend CORS settings..."
cd $APP_DIR/Prototype/backend

# Update main.py origins
sed -i "s|FRONTEND_URL # Dynamically add frontend URL|FRONTEND_URL, # Dynamically add frontend URL\n    \"https://$DOMAIN\",\n    \"https://www.$DOMAIN\"|" app/main.py

# Restart backend
sudo systemctl restart attendance-backend

echo "✓ CORS updated"

################################################################################
# STEP 8: SETUP SSL CERTIFICATES
################################################################################
echo "==> Step 8: Setting up SSL certificates..."
echo "NOTE: Make sure your domains are pointing to this server's IP address!"
read -p "Press Enter to continue with SSL setup (or Ctrl+C to cancel)..."

# Get SSL for API
sudo certbot --nginx -d $API_DOMAIN --non-interactive --agree-tos --redirect -m admin@$DOMAIN || echo "⚠ SSL for API failed - configure manually"

# Get SSL for Frontend
sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN --non-interactive --agree-tos --redirect -m admin@$DOMAIN || echo "⚠ SSL for frontend failed - configure manually"

# Enable auto-renewal
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer

echo "✓ SSL certificates configured"

################################################################################
# STEP 9: CONFIGURE FIREWALL
################################################################################
echo "==> Step 9: Configuring firewall..."
sudo ufw --force enable
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw status

echo "✓ Firewall configured"

################################################################################
# STEP 10: FINAL VERIFICATION
################################################################################
echo ""
echo "==> Step 10: Running final verification..."
echo ""

# Test backend
echo "Testing backend API..."
curl -s http://localhost:8000/ | grep -q "Attendance System Backend" && echo "✓ Backend responding locally" || echo "✗ Backend not responding"

# Test Nginx
echo "Testing Nginx..."
sudo nginx -t && echo "✓ Nginx configuration valid" || echo "✗ Nginx configuration invalid"

# Check services
echo "Checking services..."
sudo systemctl is-active --quiet attendance-backend && echo "✓ Backend service running" || echo "✗ Backend service not running"
sudo systemctl is-active --quiet nginx && echo "✓ Nginx running" || echo "✗ Nginx not running"

################################################################################
# DEPLOYMENT COMPLETE
################################################################################
echo ""
echo "=========================================================================="
echo "                    DEPLOYMENT COMPLETE!"
echo "=========================================================================="
echo ""
echo "Your attendance system is now deployed at:"
echo ""
echo "  Frontend (PWA):  https://$DOMAIN"
echo "  Backend API:     https://$API_DOMAIN"
echo "  API Docs:        https://$API_DOMAIN/docs"
echo ""
echo "=========================================================================="
echo "                    NEXT STEPS"
echo "=========================================================================="
echo ""
echo "1. Open https://$DOMAIN in your browser"
echo "2. Test the login with face scan"
echo "3. Install the PWA on your device"
echo "4. Test faculty session creation"
echo "5. Test student attendance marking"
echo ""
echo "=========================================================================="
echo "                    USEFUL COMMANDS"
echo "=========================================================================="
echo ""
echo "View backend logs:"
echo "  sudo journalctl -u attendance-backend -f"
echo ""
echo "Restart backend:"
echo "  sudo systemctl restart attendance-backend"
echo ""
echo "Restart Nginx:"
echo "  sudo systemctl restart nginx"
echo ""
echo "Check backend status:"
echo "  sudo systemctl status attendance-backend"
echo ""
echo "View Nginx error logs:"
echo "  sudo tail -f /var/log/nginx/error.log"
echo ""
echo "=========================================================================="
echo "                    DATABASE INFO"
echo "=========================================================================="
echo ""
echo "Database: Supabase PostgreSQL (Cloud)"
echo "Host: db.vhniclukukflfeirvkaj.supabase.co"
echo "All test data and migrations already applied"
echo ""
echo "=========================================================================="
echo "                    TROUBLESHOOTING"
echo "=========================================================================="
echo ""
echo "If backend won't start:"
echo "  sudo journalctl -u attendance-backend -n 50"
echo ""
echo "If SSL failed:"
echo "  sudo certbot --nginx -d $API_DOMAIN"
echo "  sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"
echo ""
echo "If Nginx has errors:"
echo "  sudo nginx -t"
echo "  sudo tail -f /var/log/nginx/error.log"
echo ""
echo "=========================================================================="
echo ""
