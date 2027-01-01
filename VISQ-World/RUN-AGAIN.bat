@echo off
cd /d "%~dp0"
if "%~1"=="" exit /b 1
.venv\Scripts\python.exe cast.py "%~f1"
pause
