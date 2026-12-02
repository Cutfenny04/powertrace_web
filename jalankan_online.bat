@echo off
REM POWERTRACE - kirim data Arduino ke web yang sudah di-hosting
REM Syarat: Python + pyserial (pip install pyserial). Tutup Arduino IDE dulu.
cd /d "%~dp0"
title POWERTRACE - kirim ke hosting

set /p PORT=Port Arduino (mis. COM7):
set /p POWERTRACE_URL=Alamat web hosting (mis. https://namaakun.pythonanywhere.com):
set /p POWERTRACE_TOKEN=Token pengirim (sama dengan di hosting):

python kirim_ke_hosting.py --port %PORT%
pause
