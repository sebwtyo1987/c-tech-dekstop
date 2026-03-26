@echo off
echo ================================================
echo [BUILD] Building app.exe using app.spec...
echo ================================================

REM Cek keberadaan file-file penting
if not exist "app.py" (
    echo [ERROR] File 'app.py' tidak ditemukan!
    pause
    exit /b 1
)
if not exist "app.spec" (
    echo [ERROR] File 'app.spec' tidak ditemukan!
    pause
    exit /b 1
)
if not exist "logo.ico" (
    echo [WARNING] File 'logo.ico' tidak ditemukan. Ikon aplikasi mungkin tidak akan tampil.
)
if not exist "logo.png" (
    echo [WARNING] File 'logo.png' tidak ditemukan. Logo notifikasi mungkin tidak akan tampil.
)

REM Build the executable using the spec file
echo [INFO] Menjalankan PyInstaller dengan app.spec...
pyinstaller app.spec

REM Check for errors
if %errorlevel% neq 0 (
    echo [ERROR] Gagal membangun app.exe.
    pause
    exit /b 1
)

echo [INFO] Memindahkan app.exe dari folder 'dist'...
if exist "dist\app.exe" (
    move /Y "dist\app.exe" . >nul
) else (
    echo [ERROR] app.exe tidak ditemukan di folder 'dist'.
    pause
    exit /b 1
)

echo [INFO] Membersihkan file build...
rmdir /s /q build
rmdir /s /q dist

echo.
echo [SUCCESS] app.exe berhasil dibuat!
echo Siap untuk didistribusikan melalui server update.
echo.
pause
