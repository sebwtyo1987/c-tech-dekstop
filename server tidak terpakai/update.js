const express = require('express');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');
const cors = require('cors');

const app = express();
const PORT = 5000;

// Middleware
app.use(cors());
app.use(express.json()); // Untuk membaca body JSON dari request POST

const updatesDir = path.join(__dirname, 'updates');
const updatesListFile = path.join(updatesDir, 'updates_list.json');
const notificationsFile = path.join(updatesDir, 'notifications.json');

// ==============================================================================
// Logika Server-Sent Events (SSE)
// ==============================================================================
let clients = [];
let notificationData = { active: false, message: "", type: "info" };

// Baca notifikasi awal dari file jika ada
if (fs.existsSync(notificationsFile)) {
    try {
        const fileContent = fs.readFileSync(notificationsFile, 'utf-8');
        notificationData = JSON.parse(fileContent);
    } catch (e) {
        console.error("Gagal membaca notifications.json:", e);
    }
}

function sendEventsToAll(data) {
    clients.forEach(client => client.res.write(`data: ${JSON.stringify(data)}\n\n`));
}

app.get('/api/events', (req, res) => {
    res.setHeader('Content-Type', 'text/event-stream');
    res.setHeader('Cache-Control', 'no-cache');
    res.setHeader('Connection', 'keep-alive');
    res.flushHeaders();

    const clientId = Date.now();
    const newClient = {
        id: clientId,
        res,
    };
    clients.push(newClient);
    console.log(`[SERVER] Client baru terhubung (SSE): ${clientId}`);

    // Kirim notifikasi saat ini jika aktif
    if (notificationData.active) {
        res.write(`data: ${JSON.stringify(notificationData)}\n\n`);
    }

    req.on('close', () => {
        console.log(`[SERVER] Client terputus (SSE): ${clientId}`);
        clients = clients.filter(client => client.id !== clientId);
    });
});

// Endpoint untuk memicu notifikasi (pengganti GUI)
app.post('/api/notifications', (req, res) => {
    const { active, message, type } = req.body;
    if (typeof active !== 'boolean' || !message || !type) {
        return res.status(400).json({ error: "Payload tidak valid. Butuh 'active', 'message', dan 'type'." });
    }

    notificationData = { active, message, type };

    // Simpan ke file
    fs.writeFile(notificationsFile, JSON.stringify(notificationData, null, 2), (err) => {
        if (err) {
            console.error("[SERVER] Gagal menyimpan notifications.json:", err);
            return res.status(500).json({ error: "Gagal menyimpan notifikasi." });
        }
        console.log("[SERVER] Notifikasi disimpan ke file.");
    });

    // Kirim ke semua client yang terhubung
    if (notificationData.active) {
        sendEventsToAll(notificationData);
        console.log("[SERVER] Notifikasi dikirim ke semua client.");
    }

    res.status(200).json({ message: "Notifikasi berhasil di-broadcast." });
});

// ==============================================================================
// Logika Update Aplikasi
// ==============================================================================

function calculateFileHash(filePath) {
    const fileBuffer = fs.readFileSync(filePath);
    const hashSum = crypto.createHash('sha256');
    hashSum.update(fileBuffer);
    return hashSum.digest('hex');
}

app.get('/api/updates/list', (req, res) => {
    if (!fs.existsSync(updatesListFile)) {
        return res.status(404).json({ error: "Config tidak ditemukan" });
    }

    try {
        const updatesConfig = JSON.parse(fs.readFileSync(updatesListFile, 'utf-8'));
        
        // Tambahkan info hash dan size
        if (updatesConfig.updates) {
            updatesConfig.updates.forEach(update => {
                const filePath = path.join(updatesDir, update.file);
                if (fs.existsSync(filePath)) {
                    update.size = fs.statSync(filePath).size;
                    update.hash = calculateFileHash(filePath);
                }
            });
        }

        res.json(updatesConfig);
    } catch (e) {
        res.status(500).json({ error: e.message });
    }
});

app.get('/api/updates/download/:filename', (req, res) => {
    const { filename } = req.params;

    // Validasi keamanan
    if (filename.includes('..') || path.isAbsolute(filename)) {
        return res.status(400).send('Invalid filename');
    }

    const filePath = path.join(updatesDir, filename);

    if (!fs.existsSync(filePath)) {
        return res.status(404).send('File not found');
    }

    console.log(`[SERVER] File didownload: ${filename}`);
    res.download(filePath, filename, (err) => {
        if (err) {
            console.error(`[SERVER] Error saat download ${filename}:`, err);
        }
    });
});

app.get('/api/updates/check', (req, res) => {
    const clientVersion = req.query.version || '0.0.0';

    if (!fs.existsSync(updatesListFile)) {
        return res.status(404).json({ error: "Config tidak ditemukan" });
    }

    try {
        const updatesConfig = JSON.parse(fs.readFileSync(updatesListFile, 'utf-8'));
        const latestVersion = updatesConfig.latest_version || '0.0.0';
        const hasUpdate = clientVersion !== latestVersion;

        res.json({
            current_version: latestVersion,
            client_version: clientVersion,
            has_update: hasUpdate,
            updates_count: updatesConfig.updates ? updatesConfig.updates.length : 0
        });
    } catch (e) {
        res.status(500).json({ error: e.message });
    }
});

// Fallback untuk route yang tidak ditemukan
app.use((req, res) => {
    res.status(404).json({ error: 'Not Found' });
});

app.listen(PORT, () => {
    console.log(`[SERVER] Update Server (Node.js) berjalan di http://localhost:${PORT}`);
    console.log(`[SERVER] API Endpoints:`);
    console.log(`  - GET /api/updates/list - Daftar semua update`);
    console.log(`  - GET /api/updates/download/<filename> - Download file`);
    console.log(`  - GET /api/updates/check?version=X.X.X - Check versi`);
    console.log(`  - GET /api/events - SSE Stream`);
    console.log(`  - POST /api/notifications - Kirim notifikasi (JSON body)`);
    console.log(`[SERVER] Folder updates: ${updatesDir}`);
});

process.on('SIGINT', () => {
    console.log("\n[SERVER] Shutting down...");
    process.exit();
});


/*
Contoh penggunaan POST /api/notifications dengan curl:

curl -X POST -H "Content-Type: application/json" -d "{\"active\":true, \"message\":\"Server akan maintenance dalam 5 menit.\", \"type\":\"warning\"}" http://localhost:5000/api/notifications

Untuk mematikan notifikasi:
curl -X POST -H "Content-Type: application/json" -d "{\"active\":false, \"message\":\"\", \"type\":\"info\"}" http://localhost:5000/api/notifications

*/