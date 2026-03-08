@echo off
echo Starting Backend and Frontend Servers...
echo.

cd /d C:\Users\durga\OneDrive\Desktop\attend_f\attendance_system\Prototype\backend

echo [1/3] Starting Backend Server on port 8000...
start "Backend" cmd /k "cd /d C:\Users\durga\OneDrive\Desktop\attend_f\attendance_system\Prototype\backend && venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak >nul

echo [2/3] Starting Frontend Server on port 8080...
cd /d C:\Users\durga\OneDrive\Desktop\attend_f\attendance_system\Prototype\frontend
start "Frontend" cmd /k "cd /d C:\Users\durga\OneDrive\Desktop\attend_f\attendance_system\Prototype\frontend && python -m http.server 8080"

timeout /t 2 /nobreak >nul

echo [3/3] Installing Playwright (if needed)...
cd /d C:\Users\durga\OneDrive\Desktop\attend_f\attendance_system\Prototype\backend
venv\Scripts\python.exe -m pip install -q playwright
venv\Scripts\python.exe -m playwright install chromium

echo.
echo ========================================
echo ✅ Servers Started!
echo ========================================
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:8080
echo API Docs: http://localhost:8000/docs
echo.
echo Next: Run enrollment with:
echo   run_batch_enrollment.bat
echo ========================================
pause
