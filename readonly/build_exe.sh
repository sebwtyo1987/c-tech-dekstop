














9*#!/bin/bash
# Script untuk build server dan client EXE menggunakan PyInstaller
# Untuk Linux/Mac

echo "================================================"
echo "Update Manager - Build Script"
echo "================================================"
echo ""

# Check if PyInstaller installed
pip show pyinstaller > /dev/null 2>&1
if [ $? -ne 0 ]; then
    echo "[ERROR] PyInstaller tidak terinstall!"
    echo ""
    echo "Untuk menginstall PyInstaller, jalankan:"
    echo "  pip install pyinstaller"
    echo ""
    exit 1
fi

echo "[INFO] PyInstaller terdeteksi"
echo ""

# Build server
echo "[BUILD] Membangun server.exe..."
cd server
pyinstaller server.spec --distpath dist --workpath build
if [ $? -eq 0 ]; then
    echo "[SUCCESS] server.exe berhasil dibuat di: server/dist/server/server.exe"
else
    echo "[ERROR] Gagal membangun server.exe"
    exit 1
fi
cd ..
echo ""

# Build client
echo "[BUILD] Membangun client.exe..."
cd client
pyinstaller client.spec --distpath dist --workpath build
if [ $? -eq 0 ]; then
    echo "[SUCCESS] client.exe berhasil dibuat di: client/dist/client/client.exe"
else
    echo "[ERROR] Gagal membangun client.exe"
    exit 1
fi
cd ..
echo ""

echo "================================================"
echo "[SUCCESS] Build selesai!"
echo "================================================"
echo ""
echo "File EXE yang dihasilkan:"
echo ""
echo "1. server/dist/server/server.exe"
echo "   Jalankan dengan: ./server/dist/server/server.exe"
echo ""
echo "2. client/dist/client/client.exe"
echo "   Jalankan dengan: ./client/dist/client/client.exe"
echo ""
