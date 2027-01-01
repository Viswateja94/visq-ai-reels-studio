@echo off
setlocal
cd /d "%~dp0"
where ffprobe >nul 2>&1 || goto missing
where ffmpeg >nul 2>&1 || goto missing
if not exist ".venv\Scripts\python.exe" (
 where py >nul 2>&1
 if errorlevel 1 (
 python -m venv .venv
 ) else (
 py -3 -m venv .venv
 )
)
if not exist ".venv\Scripts\python.exe" goto missing
".venv\Scripts\python.exe" -c "import PIL,fontTools" 2>nul || ".venv\Scripts\python.exe" -m pip install Pillow fonttools
if errorlevel 1 goto missing
".venv\Scripts\python.exe" app.py
if errorlevel 1 pause
exit /b
:missing
echo Check Python 3, FFmpeg and internet. See FIRST-STEPS.txt.
pause
