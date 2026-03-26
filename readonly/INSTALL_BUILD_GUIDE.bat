@echo off
echo ================================================
echo Update Manager - Installation & Build Guide
echo ================================================
echo.
echo LANGKAH 1: Install PyInstaller
echo ================================================
echo.
echo Buka PowerShell atau Command Prompt dan jalankan:
echo.
echo   pip install pyinstaller
echo.
echo Tunggu hingga selesai...
echo.
pause

echo.
echo ================================================
echo LANGKAH 2: Siapkan File Update
echo ================================================
echo.
echo 1. Buat/edit file yang ingin di-update
echo    Letakkan file di: aplikasi\server\updates\
echo.
echo 2. Update daftar file di:
echo    aplikasi\server\updates\updates_list.json
echo.
echo    Format JSON:
echo    {
echo      "latest_version": "1.0.1",
echo      "updates": [
echo        {
echo          "file": "app.py",
echo          "description": "Description",
echo          "version": "1.0.1"
echo        }
echo      ]
echo    }
echo.
echo 3. Update path tujuan di:
echo    aplikasi\client\client_config.json
echo.
pause

echo.
echo ================================================
echo LANGKAH 3: Build EXE
echo ================================================
echo.
echo Buka PowerShell/CMD dan jalankan:
echo.
echo   cd aplikasi
echo   build_exe.bat
echo.
echo Tunggu proses build (2-3 menit)...
echo.
pause

echo.
echo ================================================
echo LANGKAH 4: Jalankan Server
echo ================================================
echo.
echo Tutorial:
echo.
echo 1. Buka PowerShell/CMD
echo 2. Navigate ke folder aplikasi:
echo    cd aplikasi
echo.
echo 3. Jalankan server:
echo    .\server\dist\server\server
echo.
echo 4. Jika sudah run, output akan menampilkan:
echo    [SERVER] Update Server berjalan di http://localhost:5000
echo.
pause

echo.
echo ================================================
echo LANGKAH 5: Jalankan Client
echo ================================================
echo.
echo Tutorial:
echo.
echo 1. Buka PowerShell/CMD BARU
echo 2. Navigate ke folder aplikasi:
echo    cd aplikasi
echo.
echo 3. Jalankan client:
echo    .\client\dist\client\client
echo.
echo 4. Menu akan tampil, pilih opsi:
echo    1 = Check versi
echo    2 = Lihat daftar update
echo    3 = Proses semua update
echo    4 = Keluar
echo.
pause

echo.
echo ================================================
echo STRUKTUR FILE YANG DIHASILKAN
echo ================================================
echo.
echo Setelah build sukses, struktur akan seperti:
echo.
echo aplikasi\
echo  ├─ server\
echo  │   ├─ server.py
echo  │   ├─ server.spec
echo  │   ├─ dist\
echo  │   │   ├─ server\
echo  │   │   │   ├─ server.exe         <-- JALANKAN INI
echo  │   │   │   ├─ updates\
echo  │   │   │   └─ _internal\
echo  │   │   └─ ...
echo  │   └─ updates\
echo  │       ├─ updates_list.json
echo  │       ├─ app.py
echo  │       └─ config.json
echo  │
echo  ├─ client\
echo  │   ├─ client.py
echo  │   ├─ client.spec
echo  │   ├─ dist\
echo  │   │   ├─ client\
echo  │   │   │   ├─ client.exe         <-- JALANKAN INI
echo  │   │   │   ├─ client_config.json
echo  │   │   │   └─ _internal\
echo  │   │   └─ ...
echo  │   ├─ client_config.json
echo  │   └─ downloads\  (auto-created)
echo  │
echo  └─ app\
echo      ├─ app.py    (target aplikasi)
echo      └─ config.json
echo.
pause

echo.
echo ================================================
echo TROUBLESHOOTING
echo ================================================
echo.
echo Problem: PyInstaller not found
echo Solution: pip install pyinstaller
echo.
echo Problem: Build failed
echo Solution: 
echo   - Check if PyInstaller installed: pip show pyinstaller
echo   - Delete dist/ dan build/ folders, rebuild
echo   - Run PowerShell as Administrator
echo.
echo Problem: .exe not running
echo Solution:
echo   - Check updates_list.json exists in server\updates\
echo   - Check client_config.json in client folder
echo   - Check paths in client_config.json are correct
echo.
pause

echo.
echo ================================================
echo TIPS
echo ================================================
echo.
echo 1. Server & Client .exe bisa di-distribute ke user
echo    Tidak perlu Python installation!
echo.
echo 2. Jika ada file update baru:
echo    - Edit file di server\updates\
echo    - Update updates_list.json
echo    - Rebuild dengan build_exe.bat
echo    - Distribute server.exe baru
echo.
echo 3. Client auto-download dari server
echo    Tidak perlu manual copy file
echo.
echo 4. File lama di-backup otomatis dengan .backup extension
echo.
echo ================================================
echo DONE!
echo ================================================
echo.
pause
