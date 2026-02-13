#!/bin/bash
set -e

# CONFIGURATION - UPDATE THESE
DOMAIN="YOUR_DOMAIN"
API_DOMAIN="api.YOUR_DOMAIN"
USERNAME="YOUR_USERNAME"
APP_DIR="/home/attendance-app"

echo "==> Resuming deployment from existing repository..."

# Step 1: Setup backend
cd $APP_DIR/Prototype/backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install gunicorn

# Step 2: Create .env
cat > .env << EOF
DATABASE_URL=postgresql+psycopg2://postgres:gnanikaomkarini@154.53.46.8:5432/postgres
JWT_SECRET=4ea633bbbcbbe7dae2617478e83d42879ae0193d7109f6e131377f0de9750333
FRONTEND_URL=https://$DOMAIN
TEST_HOUR=10
EOF

echo "✓ .env created"

# Step 3: Create systemd service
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

sudo systemctl daemon-reload
sudo systemctl enable attendance-backend
sudo systemctl start attendance-backend
echo "✓ Backend service started"

# Step 4: Configure Nginx - Backend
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

# Step 5: Configure Nginx - Frontend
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

sudo ln -sf /etc/nginx/sites-available/attendance-api /etc/nginx/sites-enabled/
sudo ln -sf /etc/nginx/sites-available/attendance-frontend /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
echo "✓ Nginx configured"

# Step 6: Update frontend
cd $APP_DIR/Prototype/frontend
sed -i "/<\/body>/i <script>\nif (!localStorage.getItem('server_ip')) {\n    localStorage.setItem('server_ip', 'https://$API_DOMAIN');\n}\n</script>" index.html
echo "✓ Frontend configured"

# Step 7: Update CORS
cd $APP_DIR/Prototype/backend
sed -i "s|FRONTEND_URL # Dynamically add frontend URL|FRONTEND_URL,\n    \"https://$DOMAIN\",\n    \"https://www.$DOMAIN\"|" app/main.py
sudo systemctl restart attendance-backend
echo "✓ CORS updated"

# Step 8: Firewall
sudo ufw --force enable
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
echo "✓ Firewall configured"

echo ""
echo "=========================================================================="
echo "                    DEPLOYMENT COMPLETE!"
echo "=========================================================================="
echo ""
echo "Frontend: http://$DOMAIN"
echo "Backend:  http://$API_DOMAIN"
echo ""
echo "Next: Setup SSL with:"
echo "  sudo certbot --nginx -d $API_DOMAIN"
echo "  sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"
echo ""
echo "Check status:"
echo "  sudo systemctl status attendance-backend"
echo "  curl http://localhost:8000/"
echo ""
