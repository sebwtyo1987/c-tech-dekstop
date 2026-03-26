# Update Manager - Architecture Overview
## Struktur Folder Baru vs Lama

---

## 📊 PERBANDINGAN STRUKTUR

### STRUKTUR LAMA (7+ Folder)

```
python/
├── server/              ← Server code
│   ├── server.py
│   └── config_helper.py
├── client/              ← Client code
│   └── client.py
├── updates/             ← Update files
│   ├── app.py
│   ├── config.json
│   └── updates_list.json
├── app/                 ← Target app (terpisah)
│   ├── app.py
│   └── config.json
├── downloads/           ← Downloaded files (client)
├── client_config.json   ← Client config (root level)
└── [Documentation files]

MASALAH:
✗ File tersebar
✗ Tidak organis
✗ Sulit track mana yang belong ke apa
✗ Kompleks untuk development
```

### STRUKTUR BARU (3 Folder Utama + Build Scripts)

```
aplikasi/
├── server/              ← Server (ALL-IN-ONE)
│   ├── server.py        ├─ Source code
│   ├── server.spec      ├─ Build config
│   ├── updates/         ├─ Update files
│   │   ├── app.py
│   │   ├── config.json
│   │   └── updates_list.json
│   └── dist/            └─ Built executable (after build)
│       ├── server/
│       │   ├── server.exe
│       │   ├── updates/
│       │   └── _internal/
│
├── client/              ← Client (ALL-IN-ONE)
│   ├── client.py        ├─ Source code
│   ├── client.spec      ├─ Build config
│   ├── client_config.json ├─ Configuration
│   ├── downloads/       ├─ Downloaded files (auto)
│   └── dist/            └─ Built executable (after build)
│       ├── client/
│       │   ├── client.exe
│       │   ├── client_config.json
│       │   └── _internal/
│
├── app/                 ← Target application
│   ├── app.py
│   └── config.json
│
├── build_exe.bat        ← Build script (Windows)
├── build_exe.sh         ← Build script (Linux/Mac)
├── requirements.txt     ← Build dependencies
└── [Documentation]

KEUNTUNGAN:
✓ Terorganisir dengan baik
✓ Self-contained per folder
✓ Clear separation of concerns
✓ Easy to package & deploy
✓ Build to .exe included
```

---

## 🎯 FOLDER RESPONSIBILITY

### Server Folder
```
server/
├── server.py              Aplikasi server
├── server.spec            PyInstaller config →
│                          untuk build server.exe
├── updates/               File untuk di-update
│   ├── updates_list.json  ← Harus di-edit saat ada file baru
│   ├── app.py             ← File update contoh
│   └── config.json        ← File update contoh
└── dist/                  Hasil build
    └── server/
        ├── server.exe     ← Final executable
        ├── updates/       (auto-bundled)
        └── _internal/     (dependencies)

Tanggung jawab:
- Serve file update via HTTP
- List available updates
- Download handler
- Version check
```

### Client Folder
```
client/
├── client.py              Aplikasi client
├── client.spec            PyInstaller config →
│                          untuk build client.exe
├── client_config.json     Konfigurasi path tujuan
│                          ← Harus di-edit sesuai destination
├── downloads/             Folder untuk file download (auto-created)
└── dist/                  Hasil build
    └── client/
        ├── client.exe     ← Final executable
        ├── client_config.json (auto-bundled)
        └── _internal/     (dependencies)

Tanggung jawab:
- Connect ke server
- Download update files
- Verify file integrity
- Apply update
- User interface (menu)
```

### App Folder
```
app/
├── app.py                 Target aplikasi v1.0.0
└── config.json            Target config v1.0.0

Tanggung jawab:
- Menyimpan aplikasi yang akan di-update
- Backup otomatis sebelum update
- Final destination untuk file update
```

---

## 🔄 ALUR DATA & FILE FLOW

```
DEVELOPMENT PHASE:
┌─────────────────┐
│  Edit source    │
│   files (.py)   │
└────────┬────────┘
         │
         ↓
┌─────────────────┐
│ Edit updates &  │
│ config files    │
│ (JSON)          │
└────────┬────────┘
         │
         ↓
BUILD PHASE (build_exe.bat):
┌─────────────────────────────────────┐
│ PyInstaller                         │
│ - Compile server.py → server.exe    │
│ - Bundle updates/ folder            │
│ - Copy to dist/server/              │
└────────┬────────────────────────────┘
         │
         ├────────────────┐
         │                │
         ↓                ↓
    server.exe       client.exe
    + updates/       + client_config.json
    (ready)          + downloads/
                     (ready)

DEPLOYMENT PHASE:
┌──────────────────┐       ┌──────────────────┐
│ Run server.exe   │       │ Run client.exe   │
│ @ port 5000      │◄──────┤ @ client machine │
└──────────────────┘       └──────────────────┘
         ▲                          │
         │       Download files    │
         └──────────────────────────┘
              (HTTP requests)

CLIENT UPDATE FLOW:
┌────────────────────────────────┐
│ 1. Check version               │
│ 2. Get updates list            │
│ 3. Download files              │
│ 4. Verify integrity (hash)     │
│ 5. Backup old files            │
│ 6. Apply update to app/        │
└────────────────────────────────┘
```

---

## 📦 BUILD PROCESS EXPLAINED

### Before Build
```
aplikasi/
├── server/
│   ├── server.py (source)
│   ├── server.spec (config)
│   └── updates/ (data files)
│
├── client/
│   ├── client.py (source)
│   ├── client.spec (config)
│   └── client_config.json (data file)
```

### During Build (build_exe.bat)
```
Step 1: PyInstaller reads server.spec
        ├─ Takes server.py
        ├─ Include updates/ folder
        └─ Compile to binary

Step 2: Output to server/dist/server/
        ├─ server.exe (executable)
        ├─ updates/ (copied inside)
        └─ _internal/ (Python runtime)

Step 3: Repeat for client...

Step 4: Done! Ready to distribute
```

### After Build
```
aplikasi/
├── server/dist/server/
│   ├── server.exe ✓ (ready to use)
│   ├── updates/ ✓
│   └── _internal/ ✓
│
├── client/dist/client/
│   ├── client.exe ✓ (ready to use)
│   ├── client_config.json ✓
│   └── _internal/ ✓
```

---

## 🔗 DEPENDENCY RELATIONSHIPS

```
server.py
├─ os (built-in)
├─ json (built-in)
├─ hashlib (built-in)
├─ http.server (built-in)
├─ urllib.parse (built-in)
└─ shutil (built-in)
   → PyInstaller bundles Python runtime
   → Result: server.exe (bundled, standalone)

client.py
├─ os (built-in)
├─ json (built-in)
├─ hashlib (built-in)
├─ urllib.request (built-in)
└─ shutil (built-in)
   → PyInstaller bundles Python runtime
   → Result: client.exe (bundled, standalone)

Key: NO external dependencies!
     Only Python standard library used
     → Easier to bundle
     → Smaller .exe size
     → No dependency hell
```

---

## 🚀 DEPLOYMENT SCENARIOS

### Scenario 1: Single Company Internal Use

```
DEVELOPMENT MACHINE (you):
1. Edit server code & update files
2. Run build_exe.bat
3. Get server.exe & client.exe

SERVER MACHINE:
1. Copy server\dist\server\ here
2. Run server.exe
3. Done! Running 24/7

CLIENT MACHINES (users):
1. Copy client\dist\client\ here
2. Run client.exe
3. Automatic update from server

Benefits:
✓ No Python installation needed
✓ Professional setup
✓ Easy distribution
```

### Scenario 2: Commercial Product

```
DEVELOPMENT:
1. Build server.exe & client.exe
2. Create installer (optional)
3. Sign .exe with certificate (optional)

DISTRIBUTION:
1. Upload to download server
2. Users download client.exe
3. Run client.exe
4. Auto-update from your server

Benefits:
✓ Licensed product
✓ Update mechanism built-in
✓ No version fragmentation
```

### Scenario 3: Enterprise Deployment

```
CENTRAL SERVER:
1. Deploy server.exe (runs 24/7)
2. Manage update files
3. Host latest versions

CLIENT WORKSTATIONS:
1. Deploy client.exe (via GPO/SCCM)
2. Auto-check for updates
3. Deploy patches automatically

Benefits:
✓ Centralized update management
✓ Automated deployment
✓ Version control
✓ Security compliance
```

---

## 📈 SCALABILITY

### Development (1 developer)
```
Single folder: aplikasi/
- One build script
- One person managing
- Simple structure
```

### Small Team (3-5 developers)
```
Multiple branches:
- dev/ (development)
- staging/ (test build)
- prod/ (production build)

One automated build pipeline:
- build_exe.bat runs on each commit
- Auto-upload to artifact server
```

### Enterprise (10+ developers)
```
Full CI/CD pipeline:
- GitHub/GitLab + Actions/Pipelines
- Auto-build on commit
- Auto-deploy to staging
- Manual promote to production
- Auto-update for clients

Result: Developers commit, users auto-update!
```

---

## 🔐 SECURITY FLOW

```
Source Code (.py)
    ↓
[HIDDEN] ← Developers work here (git ignored)
    ↓
PyInstaller Compilation
    ↓
Binary Executable (.exe)
    ↓
[DELIVERED TO USERS] ← Users cannot see source

Advantages:
✓ Source code protected
✓ Intellectual property safe
✓ Code theft prevented
✓ Harder to reverse engineer
```

---

## ✅ CHECKLIST: Old → New Migration

### Before Migration
- [ ] Backup old python/ folder
- [ ] Ensure all source code in server/server.py & client/client.py
- [ ] Verify all update files exist

### During Migration
- [ ] Copy files to aplikasi/
- [ ] Verify folder permissions
- [ ] Test with .py first (no build)
- [ ] Build .exe (build_exe.bat)
- [ ] Test .exe on clean machine (no Python)

### After Migration
- [ ] Delete old python/ folder (or archive)
- [ ] Use aplikasi/ as primary development
- [ ] Distribute .exe files to users
- [ ] Update documentation
- [ ] Train team on new process

---

## 📝 SUMMARY

| Aspect | Old Structure | New Structure |
|--------|---------------|---------------|
| **Folders** | 7+ scattered | 3 organized |
| **Clarity** | Confused | Clear roles |
| **Development** | Ad-hoc | Structured |
| **Distribution** | .py (need Python) | .exe (standalone) |
| **Deployment** | Manual setup | One-click run |
| **Maintenance** | Complex | Simple |
| **Security** | Source visible | Compiled binary |
| **Professional** | Basic | Enterprise-grade |

---

**Ringkasan**: Struktur baru JAUH lebih baik untuk development, deployment, dan user experience!

**Last Updated**: 25 Februari 2026
