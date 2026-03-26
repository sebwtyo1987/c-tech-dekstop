# Update Manager - Build EXE Version
## Struktur Folder Baru & Panduan Build Executable

---

## 📦 STRUKTUR FOLDER BARU (Simplified)

```
aplikasi/
│
├─ 🖥️  SERVER FOLDER
│   ├─ server.py                 <- Source code server
│   ├─ server.exe                <- Executable (dihasilkan dari build)
│   ├─ server.spec               <- PyInstaller spec file
│   └─ 📁 updates/               <- Folder penyimpanan file update
│       ├─ updates_list.json     <- Konfigurasi daftar file
│       ├─ app.py                <- File untuk di-update
│       └─ config.json           <- File untuk di-update
│
├─ 💻 CLIENT FOLDER
│   ├─ client.py                 <- Source code client
│   ├─ client.exe                <- Executable (dihasilkan dari build)
│   ├─ client.spec               <- PyInstaller spec file
│   ├─ client_config.json        <- Konfigurasi path tujuan
│   └─ 📁 downloads/             <- Folder download (auto-created)
│
├─ 📲 APP FOLDER
│   ├─ app.py                    <- Target aplikasi v1.0.0
│   └─ config.json               <- Target config v1.0.0
│
├─ 🔧 BUILD SCRIPTS
│   ├─ build_exe.bat             <- Build script untuk Windows
│   ├─ build_exe.sh              <- Build script untuk Linux/Mac
│   └─ QUICK_START.bat           <- Quick start guide
│
└─ 📚 DOKUMENTASI
    ├─ README_BUILD.md           <- File ini
    └─ KEUNTUNGAN.md             <- Keuntungan menggunakan EXE
```

---

## ✨ KEUNTUNGAN STRUKTUR BARU

| Aspek | Sebelumnya | Sekarang |
|-------|-----------|---------|
| **Folder** | 7+ folder terpisah | Hanya 3 folder (server, client, app) |
| **Delivery** | Harus punya Python | Cukup .exe, tidak perlu Python |
| **Setup** | Kompleks, banyak dependency | Simple, copy .exe dan jalankan |
| **Pengembangan** | File tersebar | Self-contained, terorganisir |
| **Maintenance** | Sulit track file | Lebih mudah |
| **Security** | Source code terlihat | Compiled binary (lebih aman) |

---

## 🚀 CARA SETUP & BUILD EXE

### STEP 1: Persiapan (Hanya 1x)

1. **Install PyInstaller**
   ```powershell
   pip install pyinstaller
   ```

2. **Verifikasi instalasi**
   ```powershell
   pyinstaller --version
   ```

### STEP 2: Siapkan File Update

1. **Buat/edit file yang ingin di-update**
   ```
   aplikasi/server/updates/
   ├─ app.py
   ├─ config.json
   └─ requirements.txt
   ```

2. **Update `server/updates/updates_list.json`**
   ```json
   {
     "latest_version": "1.0.1",
     "updates": [
       {
         "file": "app.py",
         "description": "Aplikasi dengan bug fix",
         "version": "1.0.1"
       },
       {
         "file": "config.json",
         "description": "Konfigurasi baru",
         "version": "1.0.1"
       }
     ]
   }
   ```

3. **Update `client/client_config.json`**
   ```json
   {
     "server_url": "http://localhost:5000",
     "latest_version": "1.0.1",
     "updates": [
       {
         "file": "app.py",
         "destination": "C:\\Users\\server\\Desktop\\python\\aplikasi\\app\\app.py"
       },
       {
         "file": "config.json",
         "destination": "C:\\Users\\server\\Desktop\\python\\aplikasi\\app\\config.json"
       }
     ]
   }
   ```

### STEP 3: Build EXE

**Untuk Windows:**
```powershell
cd C:\Users\server\Desktop\python\aplikasi
build_exe.bat
```

**Untuk Linux/Mac:**
```bash
cd /path/to/aplikasi
bash build_exe.sh
```

### STEP 4: File EXE Siap Digunakan

Setelah build selesai:

```
server/dist/server/
├─ server.exe              <- Jalankan ini
├─ updates/                (Included)
└─ _internal/              (Dependencies - auto-included)

client/dist/client/
├─ client.exe              <- Jalankan ini
├─ client_config.json      (Included)
└─ _internal/              (Dependencies - auto-included)
```

---

## ▶️ CARA MENJALANKAN EXE

### Terminal 1: Jalankan Server

**Step 1: Buka PowerShell/CMD**

**Step 2: Navigate ke folder aplikasi**
```powershell
cd C:\Users\server\Desktop\python\aplikasi
```

**Step 3: Jalankan server.exe**
```powershell
.\server\dist\server\server.exe
```

**Output yang diharapkan:**
```
[SERVER] Update Server berjalan di http://localhost:5000
[SERVER] API Endpoints:
  - GET /api/updates/list - Daftar semua update
  - GET /api/updates/download/<filename> - Download file
  - GET /api/updates/check?version=X.X.X - Check versi
[SERVER] Folder updates: ...
```

### Terminal 2: Jalankan Client (BARU)

**Step 1: Buka PowerShell/CMD BARU**

**Step 2: Navigate ke folder aplikasi**
```powershell
cd C:\Users\server\Desktop\python\aplikasi
```

**Step 3: Jalankan client.exe**
```powershell
.\client\dist\client\client.exe
```

**Output & Menu yang muncul:**
```
==================================================
Update Client v1.0.0
==================================================

Menu:
1. Check versi update
2. Lihat daftar update
3. Proses semua update
4. Keluar

Pilih menu (1-4):
```

### Terminal 3: Opsional - Verifikasi Update

Setelah client selesai, cek file di `app/`:
```powershell
Get-Content C:\Users\server\Desktop\python\aplikasi\app\app.py
```

---

## 📋 DETAIL SETIAP FILE PENTING

### server/server.py
- HTTP REST server untuk serve file update
- Automatically detects `updates/` folder
- Menghitung hash file otomatis
- No external dependencies (built-in modules only)

### server/server.spec
- PyInstaller configuration untuk build server.exe
- Include folder `updates/` dalam executable
- Specifies data files yang perlu di-bundle

### server/updates/updates_list.json
- Daftar file yang tersedia untuk di-update
- Field: file, description, version, size, hash
- HARUS di-update saat ada file baru

### client/client.py
- HTTP client untuk download & apply update
- Menu interaktif (4 pilihan)
- Verify file integrity dengan hash
- Auto-backup file lama sebelum update
- Self-contained (semua path relatif)

### client/client.spec
- PyInstaller configuration untuk build client.exe
- Include data: client_config.json, downloads/
- Console application

### client/client_config.json
- Konfigurasi untuk client
- Field: server_url, latest_version, updates
- Setiap file perlu path tujuan yang benar
- HARUS di-update sesuai destination path

### build_exe.bat
- Automated build script untuk Windows
- Check PyInstaller installation
- Build server.exe kemudian client.exe
- Error handling dan status reporting

---

## 🔍 TROUBLESHOOTING BUILD

### Error: PyInstaller not installed
```
Solusi:
pip install pyinstaller
```

### Error: File not found dalam build
```
Solusi:
- Pastikan file ada di folder yang benar
- Update .spec file dengan path yang tepat
- Cek case sensitivity nama file
```

### Error: Access denied saat build
```
Solusi:
- Jalankan PowerShell/CMD sebagai Administrator
- Tutup semua .exe yang sedang berjalan
```

### EXE error saat run
```
Solusi:
- Pastikan updates_list.json ada di server/updates/
- Pastikan client_config.json ada di client/
- Cek path dalam client_config.json benar
```

---

## 🎯 CONTOH SKENARIO LENGKAP

### Scenario: Update app.py dari v1.0.0 ke v1.0.1

**Step 1: Edit file**
```
Buat file: aplikasi/server/updates/app.py
Isi dengan kode v1.0.1
```

**Step 2: Update server config**
```json
// aplikasi/server/updates/updates_list.json
{
  "latest_version": "1.0.1",
  "updates": [
    {
      "file": "app.py",
      "description": "Bug fix update",
      "version": "1.0.1"
    }
  ]
}
```

**Step 3: Update client config**
```json
// aplikasi/client/client_config.json
{
  "latest_version": "1.0.1",
  "updates": [
    {
      "file": "app.py",
      "destination": "C:\\Users\\server\\Desktop\\python\\aplikasi\\app\\app.py"
    }
  ]
}
```

**Step 4: Build EXE**
```powershell
cd aplikasi
build_exe.bat
```

**Step 5: Distribute**
```
server/dist/server/server.exe -> Distribute ke server
client/dist/client/client.exe -> Distribute ke client
```

**Step 6: Run**
```powershell
# Terminal 1
server\dist\server\server.exe

# Terminal 2
client\dist\client\client.exe
# Pilih menu 3: Proses semua update
```

**Step 7: Verify**
```powershell
Get-Content app\app.py
# Output akan menunjukkan v1.0.1
```

---

## 📦 DEPLOYMENT

### Untuk Single Machine
```
1. Build EXE dari development folder
2. Copy server\dist\server\ ke lokasi server
3. Copy client\dist\client\ ke lokasi client
4. Run server.exe di server
5. Run client.exe di client
```

### Untuk Multiple Machines
```
1. Build EXE di development machine
2. Create deployment package:
   - server_v1.0.1.zip (isi: server.exe + updates/)
   - client_v1.0.1.zip (isi: client.exe + client_config.json)
3. Distribute ke target machines
4. User hanya perlu extract dan run .exe
5. No Python installation required!
```

---

## ✅ CHECKLIST SEBELUM BUILD

- [ ] File update sudah di-siapkan di server/updates/
- [ ] updates_list.json sudah di-update dengan file baru
- [ ] client_config.json sudah updated destination path
- [ ] PyInstaller sudah terinstall (`pip install pyinstaller`)
- [ ] Tidak ada PowerShell/CMD window yang sedang run server/client
- [ ] Folder `server/build/` dan `server/dist/` boleh dihapus sebelum build
- [ ] Folder `client/build/` dan `client/dist/` boleh dihapus sebelum build

---

## 💡 TIPS TAMBAHAN

1. **Faster Build**: Delete `build/` dan `dist/` folders sebelum rebuild
2. **Smaller EXE**: Gunakan `--onefile` option di PyInstaller
3. **Icon**: Tambahkan icon ke .exe dengan `--icon=icon.ico`
4. **Hidden Imports**: Edit .spec file jika ada import yang hilang
5. **Testing**: Always test .exe sebelum distribute

---

## 📞 FAQ

**Q: Apakah user harus install Python?**
A: Tidak! User hanya perlu menjalankan .exe

**Q: Berapa ukuran file .exe?**
A: ~10-15MB per executable (sudah include Python interpreter)

**Q: Bisakah saya edit .exe setelah build?**
A: Tidak, harus rebuild dari source. Tapi data files (updates_list.json) bisa diedit

**Q: Apakah semua OS support?**
A: Windows .exe hanya untuk Windows. Untuk Linux/Mac, build di OS tersebut

**Q: Bagaimana kalau server/client error?**
A: Cek terminal output untuk error messages, lihat troubleshooting section

---

**Last Updated**: 25 Februari 2026
**Version**: 1.0.0
