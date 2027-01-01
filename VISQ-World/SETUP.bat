@echo off
cd /d "%~dp0"
where curl || goto fail
where ffmpeg || goto fail
python -m venv .venv || goto fail
.venv\Scripts\python.exe -m pip install piper-tts==1.9.3 || goto fail
.venv\Scripts\python.exe voices.py setup || goto fail
pause
exit /b 0
:fail
echo Setup incomplete. Check messages above.
pause
exit /b 1
