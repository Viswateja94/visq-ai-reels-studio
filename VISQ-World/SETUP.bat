@echo off
cd /d "%~dp0"
where ffmpeg || goto fail
where blender || goto fail
where curl || goto fail
if not exist ".venv\Scripts\python.exe" python -m venv .venv || goto fail
".venv\Scripts\python.exe" voices.py setup || goto fail
echo Ready. Provide original recorded WAV files in OPEN.bat.
pause
exit /b 0
:fail
echo Install Blender, FFmpeg and Rhubarb Lip Sync, then try again.
pause
exit /b 1
