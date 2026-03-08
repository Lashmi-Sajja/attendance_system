@echo off
echo ========================================
echo Enroll Students - Roll Numbers Only
echo ========================================
echo.
echo This will:
echo  - Scan all images in the folder you specify
echo  - Extract roll numbers from filenames
echo  - Generate face embeddings automatically
echo  - Store in database
echo.
echo Image naming examples:
echo   24WH1A0527.jpg
echo   student_24WH1A6601.png
echo   24wh1a0501_photo.jpeg
echo.
echo The script will ask you for the folder path.
echo.
pause

cd /d C:\Users\durga\OneDrive\Desktop\attend_f\attendance_system\Prototype\backend

venv\Scripts\python.exe enroll_rollnumbers_only.py

echo.
pause
