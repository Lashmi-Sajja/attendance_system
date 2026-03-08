#!/bin/bash

echo "========================================"
echo "Attendance System - Complete Setup"
echo "========================================"
echo ""

# Check if running in WSL
if grep -qi microsoft /proc/version; then
    echo "[INFO] Running in WSL"
    IMAGE_FOLDER="/mnt/c/Users/durga/Downloads/Photos"
else
    echo "[INFO] Running in Linux"
    IMAGE_FOLDER="$1"
    if [ -z "$IMAGE_FOLDER" ]; then
        echo "[ERROR] Please provide image folder path"
        echo "Usage: ./complete_setup.sh /path/to/images"
        exit 1
    fi
fi

cd /mnt/c/Users/durga/OneDrive/Desktop/attend_f/attendance_system

# Step 1: Start Database
echo "[1/6] Starting PostgreSQL database..."
cd full_app
if command -v docker-compose &> /dev/null; then
    docker-compose up -d
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to start database. Is Docker running?"
        exit 1
    fi
    echo "Waiting for database to be ready..."
    sleep 5
else
    echo "[WARNING] Docker not found. Assuming PostgreSQL is already running..."
fi
cd ..

# Step 2: Setup Python environment
echo ""
echo "[2/6] Setting up Python environment..."
cd Prototype/backend
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

source venv/bin/activate

# Step 3: Install dependencies
echo ""
echo "[3/6] Installing Python dependencies..."
pip install -q -r requirements.txt
pip install -q playwright
playwright install chromium

# Step 4: Run migrations
echo ""
echo "[4/6] Running database migrations..."
alembic upgrade head
if [ $? -ne 0 ]; then
    echo "[ERROR] Migration failed. Check database connection."
    exit 1
fi

# Step 5: Start servers
echo ""
echo "[5/6] Starting backend server..."
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
sleep 3

echo "Starting frontend server..."
cd ../frontend
python3 -m http.server 8080 &
FRONTEND_PID=$!
sleep 2

# Step 6: Run batch enrollment
echo ""
echo "[6/6] Running batch enrollment..."
cd ../backend
python batch_enroll.py "$IMAGE_FOLDER" student

echo ""
echo "========================================"
echo "Setup Complete!"
echo "========================================"
echo "Backend:  http://localhost:8000"
echo "Frontend: http://localhost:8080"
echo "API Docs: http://localhost:8000/docs"
echo ""
echo "To stop servers:"
echo "  kill $BACKEND_PID $FRONTEND_PID"
echo "========================================"
