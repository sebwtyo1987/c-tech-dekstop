@echo off
REM Script untuk build server.exe dan client.exe menggunakan PyInstaller
REM Pastikan PyInstaller sudah terinstall: pip install pyinstaller

echo ================================================
echo Update Manager - Build EXE Script
echo ================================================
echo.

REM Check if PyInstaller installed
python -m pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] PyInstaller tidak terinstall!
    echo.
    echo Untuk menginstall PyInstaller, jalankan:
    echo   pip install pyinstaller
    echo.
    pause
    exit /b 1
)

echo [INFO] PyInstaller terdeteksi
echo.

REM Build server.exe
echo [BUILD] Membangun server.exe...
cd server
pyinstaller server.spec --distpath dist --workpath build
if %errorlevel% equ 0 (
    echo [SUCCESS] server.exe berhasil dibuat di: server\dist\server\server.exe
) else (
    echo [ERROR] Gagal membangun server.exe
    pause
    exit /b 1
)
cd ..
echo.

REM Build client.exe
echo [BUILD] Membangun client.exe...
cd client
pyinstaller client.spec --distpath dist --workpath build
if %errorlevel% equ 0 (
    echo [SUCCESS] client.exe berhasil dibuat di: client\dist\client\client.exe
) else (
    echo [ERROR] Gagal membangun client.exe
    pause
    exit /b 1
)
cd ..
echo.

echo ================================================
echo [SUCCESS] Build selesai!
echo ================================================
echo.
echo File EXE yang dihasilkan:
echo.
echo 1. server\dist\server\server.exe
echo    - Jalankan dengan: server\dist\server\server.exe
echo.
echo 2. client\dist\client\client.exe
echo    - Jalankan dengan: client\dist\client\client.exe
echo.
echo File yang diperlukan harus ada di folder:
echo - server\updates\     (untuk file update)
echo - client\client_config.json (konfigurasi client)
echo.
echo ================================================
echo.
pause
