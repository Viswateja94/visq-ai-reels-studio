@echo off
cd /d "%~dp0"
echo 1 - Brass    32 - Limewash    42 - Glass    55 - Salt
set /p "VISQID=Style number: "
py -3 -c "import os,subprocess,sys; sys.exit(subprocess.call([sys.executable,'cpp_demo.py',os.environ.get('VISQID','1')]))"
pause
