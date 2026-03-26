import os
import json
import hashlib
import shutil
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import threading
import sys
import socketserver
import time

# Global variables for SSE
NOTIF_DATA = {"active": False, "message": "", "type": "info"}
NOTIF_TIMESTAMP = 0


class UpdateServer(BaseHTTPRequestHandler):
    """HTTP Server untuk melayani file update"""
    
    def do_GET(self):
        parsed_path = urlparse(self.path)
        query_params = parse_qs(parsed_path.query)
        
        # Tentukan folder updates berdasarkan lokasi script
        updates_dir = os.path.join(os.path.dirname(__file__), 'updates')
        config_file = os.path.join(updates_dir, 'updates_list.json')
        
        # Route untuk list update
        if parsed_path.path == '/api/updates/list':
            self.handle_list_updates(config_file, updates_dir)
        
        # Route untuk download file
        elif parsed_path.path.startswith('/api/updates/download/'):
            filename = parsed_path.path.split('/api/updates/download/')[-1]
            self.handle_download_file(filename, updates_dir)
        
        # Route untuk check versi
        elif parsed_path.path == '/api/updates/check':
            self.handle_check_version(query_params, config_file)
        
        # Route untuk SSE Events
        elif parsed_path.path == '/api/events':
            self.handle_sse()
        
        else:
            self.send_error(404, 'Not Found')
    
    def handle_list_updates(self, config_file, updates_dir):
        """Mengembalikan daftar semua file yang tersedia untuk update"""
        try:
            if not os.path.exists(config_file):
                self.send_response(404)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({"error": "Config tidak ditemukan"}).encode())
                return
            
            with open(config_file, 'r') as f:
                updates_config = json.load(f)
            
            # Tambahkan informasi ukuran file dan hash
            for update in updates_config.get('updates', []):
                file_path = os.path.join(updates_dir, update['file'])
                if os.path.exists(file_path):
                    update['size'] = os.path.getsize(file_path)
                    update['hash'] = self.calculate_file_hash(file_path)
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(updates_config).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
    
    def handle_download_file(self, filename, updates_dir):
        """Download file update"""
        try:
            # Validasi filename untuk menghindari path traversal attack
            if '..' in filename or filename.startswith('/'):
                self.send_error(400, 'Invalid filename')
                return
            
            file_path = os.path.join(updates_dir, filename)
            
            if not os.path.exists(file_path):
                self.send_error(404, 'File not found')
                return
            
            # Baca dan kirim file
            self.send_response(200)
            self.send_header('Content-type', 'application/octet-stream')
            self.send_header('Content-Disposition', f'attachment; filename="{os.path.basename(file_path)}"')
            self.end_headers()
            
            with open(file_path, 'rb') as f:
                shutil.copyfileobj(f, self.wfile)
            
            print(f"[SERVER] File didownload: {filename}")
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
    
    def handle_check_version(self, query_params, config_file):
        """Check versi aplikasi client"""
        try:
            client_version = query_params.get('version', ['0.0.0'])[0]
            
            with open(config_file, 'r') as f:
                updates_config = json.load(f)
            
            latest_version = updates_config.get('latest_version', '0.0.0')
            has_update = client_version != latest_version
            
            response = {
                "current_version": latest_version,
                "client_version": client_version,
                "has_update": has_update,
                "updates_count": len(updates_config.get('updates', []))
            }
            
            self.send_response(200)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(response).encode())
            
        except Exception as e:
            self.send_response(500)
            self.send_header('Content-type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode())
    
    def handle_sse(self):
        """Handle Server-Sent Events"""
        self.send_response(200)
        self.send_header('Content-type', 'text/event-stream')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Connection', 'keep-alive')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        
        last_ts = 0
        try:
            while True:
                global NOTIF_DATA, NOTIF_TIMESTAMP
                if NOTIF_TIMESTAMP > last_ts:
                    if NOTIF_DATA.get('active'):
                        data_str = json.dumps(NOTIF_DATA)
                        self.wfile.write(f"data: {data_str}\n\n".encode())
                        self.wfile.flush()
                    last_ts = NOTIF_TIMESTAMP
                
                # Keep-alive heartbeat
                self.wfile.write(b": keep-alive\n\n")
                self.wfile.flush()
                time.sleep(1)
        except Exception:
            pass # Client disconnected

    @staticmethod
    def calculate_file_hash(file_path):
        """Hitung SHA256 hash dari file"""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def log_message(self, format, *args):
        """Custom log message"""
        print(f"[SERVER] {format % args}")


class ThreadingHTTPServer(socketserver.ThreadingMixIn, HTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        """Suppress traceback for client disconnects"""
        cls, e = sys.exc_info()[:2]
        if cls in (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            return
        super().handle_error(request, client_address)

def run_server_logic(host='localhost', port=5000):
    """Jalankan update server"""
    server_address = (host, port)
    httpd = ThreadingHTTPServer(server_address, UpdateServer)
    print(f"[SERVER] Update Server berjalan di http://{host}:{port}")
    print(f"[SERVER] API Endpoints:")
    print(f"  - GET /api/updates/list - Daftar semua update")
    print(f"  - GET /api/updates/download/<filename> - Download file")
    print(f"  - GET /api/updates/check?version=X.X.X - Check versi")
    print(f"  - GET /api/events - SSE Stream")
    print(f"[SERVER] Folder updates: {os.path.join(os.path.dirname(__file__), 'updates')}")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[SERVER] Shutting down...")
        httpd.shutdown()


class ServerGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ctect Server Manager")
        self.geometry("600x500")
        
        self.updates_dir = os.path.join(os.path.dirname(__file__), 'updates')
        if not os.path.exists(self.updates_dir):
            os.makedirs(self.updates_dir)
            
        self.create_widgets()
        self.load_current_notification()
        
        # Redirect stdout to GUI console
        sys.stdout = self.ConsoleRedirector(self.log_area)
        sys.stderr = self.ConsoleRedirector(self.log_area)
        
        # Start server in background thread
        self.server_thread = threading.Thread(target=run_server_logic, daemon=True)
        self.server_thread.start()

    def create_widgets(self):
        # Main Container
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Notification Section
        notif_frame = ttk.LabelFrame(main_frame, text="Broadcast Notifikasi ke Client", padding="10")
        notif_frame.pack(fill=tk.X, pady=(0, 10))
        notif_frame.columnconfigure(1, weight=1)
        
        # Message Input
        ttk.Label(notif_frame, text="Pesan:").grid(row=0, column=0, sticky="w", pady=5)
        self.msg_entry = ttk.Entry(notif_frame, width=50)
        self.msg_entry.grid(row=0, column=1, columnspan=2, sticky="ew", padx=5, pady=5)
        
        # Type Selection
        ttk.Label(notif_frame, text="Tipe:").grid(row=1, column=0, sticky="w", pady=5)
        self.type_var = tk.StringVar(value="info")
        type_combo = ttk.Combobox(notif_frame, textvariable=self.type_var, state="readonly", width=10)
        type_combo['values'] = ('info', 'warning', 'error')
        type_combo.grid(row=1, column=1, sticky="w", padx=5, pady=5)
        
        # Active Checkbox
        self.active_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(notif_frame, text="Aktifkan Notifikasi", variable=self.active_var).grid(row=1, column=2, sticky="w", padx=5)
        
        # Buttons
        btn_frame = ttk.Frame(notif_frame)
        btn_frame.grid(row=2, column=0, columnspan=3, pady=10)
        
        ttk.Button(btn_frame, text="Simpan & Kirim", command=self.save_notification).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Hapus / Matikan", command=self.clear_notification).pack(side=tk.LEFT, padx=5)
        
        # Log Section
        log_frame = ttk.LabelFrame(main_frame, text="Server Logs", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        self.log_area = scrolledtext.ScrolledText(log_frame, height=10, state='disabled')
        self.log_area.pack(fill=tk.BOTH, expand=True)

    def load_current_notification(self):
        notif_file = os.path.join(self.updates_dir, 'notifications.json')
        if os.path.exists(notif_file):
            try:
                with open(notif_file, 'r') as f:
                    data = json.load(f)
                    self.msg_entry.insert(0, data.get('message', ''))
                    self.type_var.set(data.get('type', 'info'))
                    self.active_var.set(data.get('active', False))
                    
                    # Update SSE globals on load
                    global NOTIF_DATA, NOTIF_TIMESTAMP
                    NOTIF_DATA = data
                    NOTIF_TIMESTAMP = time.time()
            except:
                pass

    def save_notification(self):
        data = {
            "active": self.active_var.get(),
            "message": self.msg_entry.get(),
            "type": self.type_var.get()
        }
        self._write_json(data)
        
        # Update SSE globals
        global NOTIF_DATA, NOTIF_TIMESTAMP
        NOTIF_DATA = data
        NOTIF_TIMESTAMP = time.time()
        
        messagebox.showinfo("Sukses", "Notifikasi berhasil diperbarui!")

    def clear_notification(self):
        data = {"active": False, "message": "", "type": "info"}
        self.msg_entry.delete(0, tk.END)
        self.active_var.set(False)
        self._write_json(data)
        
        # Update SSE globals
        global NOTIF_DATA, NOTIF_TIMESTAMP
        NOTIF_DATA = data
        NOTIF_TIMESTAMP = time.time()
        
        messagebox.showinfo("Sukses", "Notifikasi dimatikan.")

    def _write_json(self, data):
        notif_file = os.path.join(self.updates_dir, 'notifications.json')
        with open(notif_file, 'w') as f:
            json.dump(data, f, indent=2)

    class ConsoleRedirector:
        def __init__(self, text_widget):
            self.text_widget = text_widget

        def write(self, str):
            self.text_widget.after(0, self._insert, str)

        def _insert(self, str):
            self.text_widget.configure(state='normal')
            self.text_widget.insert(tk.END, str)
            self.text_widget.see(tk.END)
            self.text_widget.configure(state='disabled')
            
        def flush(self):
            pass

if __name__ == '__main__':
    app = ServerGUI()
    app.mainloop()
