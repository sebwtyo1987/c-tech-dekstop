@echo off
echo ================================================
echo Update Manager - Quick Start Guide
echo ================================================
echo.
echo STRUKTUR FOLDER BARU (Simplified):
echo.
echo aplikasi/
echo  ├─ server/
echo  │   ├─ server.py             (Server source)
echo  │   ├─ server.exe            (Server executable)
echo  │   ├─ server.spec           (Build spec file)
echo  │   └─ updates/              (Folder untuk file update)
echo  │       ├─ updates_list.json (Konfigurasi)
echo  │       ├─ app.py
echo  │       └─ config.json
echo  │
echo  ├─ client/
echo  │   ├─ client.py             (Client source)
echo  │   ├─ client.exe            (Client executable)
echo  │   ├─ client.spec           (Build spec file)
echo  │   ├─ client_config.json    (Konfigurasi update)
echo  │   └─ downloads/            (Auto-created folder)
echo  │
echo  ├─ app/                      (Sample aplikasi target)
echo  │   ├─ app.py
echo  │   └─ config.json
echo  │
echo  ├─ build_exe.bat            (Build script - WINDOWS)
echo  └─ build_exe.sh             (Build script - LINUX/MAC)
echo.
echo ================================================
echo CARA MENGGUNAKAN:
echo ================================================
echo.
echo LANGKAH 1: Install PyInstaller (hanya 1x)
echo   pip install pyinstaller
echo.
echo LANGKAH 2: Edit file update di server\updates\
echo   - Letakkan file yang ingin di-update di sini
echo   - Update updates_list.json dengan daftar file
echo.
echo LANGKAH 3: Build EXE menggunakan script
echo   - Windows: build_exe.bat
echo   - Linux/Mac: bash build_exe.sh
echo.
echo LANGKAH 4: Jalankan server.exe
echo   - Buka PowerShell/CMD
echo   - Run: server\dist\server\server
echo.
echo LANGKAH 5: Jalankan client.exe (Terminal baru)
echo   - Buka PowerShell/CMD baru
echo   - Run: client\dist\client\client
echo.
echo ================================================
echo STRUKTUR EXE YANG DIHASILKAN:
echo ================================================
echo.
echo server\dist\server\
echo  ├─ server.exe               (Executable)
echo  ├─ updates/                 (Included dalam EXE)
echo  └─ _internal/               (Dependencies)
echo.
echo client\dist\client\
echo  ├─ client.exe               (Executable)
echo  ├─ downloads/               (Created at runtime)
echo  ├─ client_config.json       (Included)
echo  └─ _internal/               (Dependencies)
echo.
echo ================================================
echo TIPS:
echo ================================================
echo.
echo 1. Pastikan file di server\updates\ sebelum build
echo 2. Update server\updates\updates_list.json
echo 3. Update client\client_config.json dengan path tujuan
echo 4. Run build_exe.bat untuk generate .exe
echo 5. Distribusikan file .exe ke user
echo.
pause
