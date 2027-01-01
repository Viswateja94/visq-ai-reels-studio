@echo off
cd /d "%~dp0"
.venv\Scripts\python.exe cast.py story.json
pause
