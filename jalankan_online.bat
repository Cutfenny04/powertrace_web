@echo off
REM POWERTRACE - kirim data Arduino ke web yang sudah di-hosting
REM Syarat: Python + pyserial (pip install pyserial). Tutup Arduino IDE dulu.
cd /d "%~dp0"
title POWERTRACE - kirim ke hosting

set /p PORT=COM7:
set /p POWERTRACE_URL=https://fenny04.pythonanywhere.com:
set /p POWERTRACE_TOKEN=b813ddcc07f5324384890b26141d7876:

python kirim_ke_hosting.py --port %PORT%
pause
