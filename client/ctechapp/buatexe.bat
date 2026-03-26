@echo off
setlocal
cd /d "%~dp0"

echo [1/2] Install dependencies dari requitment.txt...
python -m pip install --upgrade pip
python -m pip install -r requitment.txt

echo [2/2] Build app.exe dengan app.spec...
pyinstaller --clean app.spec

echo.
echo Selesai. Cek hasil di folder dist\app.exe
pause
