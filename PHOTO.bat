@echo off
setlocal
cd /d "%~dp0"
set "APP="
for %%B in (blender.exe) do set "APP=%%~$PATH:B"
if not defined APP for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender *") do if exist "%%~D\blender.exe" set "APP=%%~D\blender.exe"
if not defined APP (
 echo Install Blender or add blender.exe to PATH.
 pause
 exit /b 1
)
"%APP%" -b --factory-startup --python-exit-code 1 -P photo_reel.py
if errorlevel 1 (
 echo Render failed. Check the message above.
 pause
 exit /b 1
)
start "" "%CD%\output"
