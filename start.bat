@echo off
cd /d "%~dp0"
python --version >nul 2>&1
if %errorlevel%==0 (
    python server.py
    pause
    goto end
)
python3 --version >nul 2>&1
if %errorlevel%==0 (
    python3 server.py
    pause
    goto end
)
echo Python not found. Downloading...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.11.9/python-3.11.9-amd64.exe' -OutFile '%TEMP%\pyinst.exe'"
"%TEMP%\pyinst.exe" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
set "PATH=%LOCALAPPDATA%\Programs\Python\Python311\;%PATH%"
python server.py
pause
:end
