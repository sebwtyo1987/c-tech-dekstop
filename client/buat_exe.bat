@echo off
REM Script untuk build client.exe menggunakan file .spec
REM Pastikan PyInstaller sudah terinstall: pip install pyinstaller

echo ================================================
echo Membangun Client GUI...
echo ================================================
echo.

REM Build client.exe menggunakan client.spec
pyinstaller client.spec

if %errorlevel% equ 0 (
    echo.
    echo [SUCCESS] client.exe berhasil dibuat di folder 'dist'.
) else (
    echo.
    echo [ERROR] Gagal membangun client.exe.
)

echo.
pause
