@echo off
REM POWERTRACE - kirim data Arduino ke web yang sudah di-hosting
REM Syarat: Python + pyserial (pip install pyserial). Tutup Arduino IDE dulu.
REM Port, alamat web, dan token diambil dari rahasia_hosting.bat (kalau ada).
REM Kalau file itu tidak ada, program akan menanyakannya.
cd /d "%~dp0"
title POWERTRACE - kirim ke hosting

if exist rahasia_hosting.bat goto pakai_file
set /p PORT=Port Arduino (mis. COM7): 
set /p POWERTRACE_URL=Alamat web hosting (mis. https://namaakun.pythonanywhere.com): 
set /p POWERTRACE_TOKEN=Token pengirim (sama dengan di hosting): 
goto jalan

:pakai_file
call rahasia_hosting.bat
echo Port   : %PORT%
echo Web    : %POWERTRACE_URL%
echo Token  : (dari rahasia_hosting.bat)

:jalan
python kirim_ke_hosting.py --port %PORT%
pause
