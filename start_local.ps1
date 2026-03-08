# Start backend in background
Start-Process powershell -ArgumentList "-NoExit -Command `"cd Prototype\backend; .\venv\Scripts\Activate.ps1; uvicorn app.main:app --host 0.0.0.0 --port 8000`""
# Start frontend in background
Start-Process powershell -ArgumentList "-NoExit -Command `"cd Prototype\frontend; python -m http.server 8080`""

Write-Host "Services are starting!"
Write-Host "Wait a few seconds, then open http://localhost:8080 in your browser."
