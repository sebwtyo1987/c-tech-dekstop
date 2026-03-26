import os
import json
import hashlib
import urllib.request
import urllib.error
from urllib.parse import urlparse
import shutil
import tkinter as tk
from tkinter import ttk, messagebox
import subprocess
import threading
import sys
import ssl

# ==============================================================================
# Bagian Logika Update (dari file asli)
# ==============================================================================


class UpdateClient:
    def __init__(self, status_callback, client_version='1.0.0'):
        """Inisialisasi Update Client dengan callback untuk status GUI"""
        self.server_url = 'http://localhost:8000'  # URL untuk update selalu localhost
        self.status_callback = status_callback

        # Self-contained folder structure
        self.base_dir = self.get_base_dir()
        self.downloads_dir = os.path.join(self.base_dir, 'files')
        self.config_file = os.path.join(self.base_dir, 'client_config.json')
        self.client_version = self.load_local_version(client_version)

        # SSL Context untuk localhost (abaikan verify)
        self.ssl_context = ssl.create_default_context()
        self.ssl_context.check_hostname = False
        self.ssl_context.verify_mode = ssl.CERT_NONE

        os.makedirs(self.downloads_dir, exist_ok=True)

    def get_base_dir(self):
        """Dapatkan direktori dasar aplikasi, bekerja untuk .py dan .exe"""
        if getattr(sys, 'frozen', False):
            # Running as a PyInstaller bundle
            return os.path.dirname(sys.executable)
        else:
            # Running as a script
            return os.path.dirname(__file__)

    def load_local_version(self, default_version):
        """Load version from client_config.json if exists"""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    data = json.load(f)
                    return data.get('latest_version', default_version)
            except:
                pass
        return default_version

    def log_status(self, message):
        """Kirim status ke GUI melalui callback"""
        if self.status_callback:
            self.status_callback(message)

    def check_for_updates(self):
        """Check apakah ada update yang tersedia"""
        try:
            self.log_status("Mengecek versi di server...")
            url = f"{self.server_url}/api/updates/check?version={self.client_version}"
            with urllib.request.urlopen(url, context=self.ssl_context) as response:
                data = json.loads(response.read().decode())

            if data.get('has_update'):
                self.log_status(
                    f"Update tersedia! Versi terbaru: {data.get('current_version')}")
            else:
                self.log_status("Aplikasi sudah dalam versi terbaru.")

            return data.get('has_update', False)

        except Exception as e:
            self.log_status(f"Error: Gagal memeriksa update. ({e})")
            return False

    def calculate_file_hash(self, file_path):
        """Hitung SHA256 hash dari file lokal"""
        sha256_hash = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for byte_block in iter(lambda: f.read(4096), b""):
                    sha256_hash.update(byte_block)
            return sha256_hash.hexdigest()
        except:
            return None

    def download_file(self, filename):
        """Download file dari server"""
        try:
            url = f"{self.server_url}/api/updates/download/{filename}"
            file_path = os.path.join(self.downloads_dir, filename)

            self.log_status(f"Mengunduh: {filename}...")
            with urllib.request.urlopen(url, context=self.ssl_context) as response, open(file_path, 'wb') as f:
                shutil.copyfileobj(response, f)

            self.log_status(f"Selesai mengunduh: {filename}")

            return file_path
        except Exception as e:
            self.log_status(f"Error: Gagal mengunduh {filename}. ({e})")
            return None

    def download_update_list(self):
        """Download daftar update dari server dan simpan sebagai client_config.json"""
        try:
            self.log_status("Mengunduh daftar file update...")
            url = f"{self.server_url}/api/updates/list"
            with urllib.request.urlopen(url, context=self.ssl_context) as response:
                data = response.read()

            with open(self.config_file, 'wb') as f:
                f.write(data)

            self.log_status("Daftar file update berhasil diunduh.")
            return True
        except Exception as e:
            self.log_status(f"Error: Gagal mengunduh daftar update. ({e})")
            return False

    def apply_update(self, filename, destination_path):
        """Terapkan update ke lokasi tujuan"""
        try:
            source_path = os.path.join(self.downloads_dir, filename)
            if not os.path.exists(source_path):
                self.log_status(
                    f"Error: File unduhan tidak ditemukan: {filename}")
                return False

            # Buat path tujuan yang lengkap dengan menggabungkannya dengan base_dir
            full_dest_path = os.path.join(self.base_dir, destination_path)

            dest_dir = os.path.dirname(full_dest_path)
            # Pastikan direktori tujuan ada
            if dest_dir:
                os.makedirs(dest_dir, exist_ok=True)

            shutil.copy2(source_path, full_dest_path)
            self.log_status(
                f"Update diterapkan: {os.path.basename(full_dest_path)}")

            return True
        except Exception as e:
            self.log_status(f"Error: Gagal menerapkan update. ({e})")
            return False

    def process_all_updates(self):
        """Proses semua update dari daftar"""
        try:
            if not os.path.exists(self.config_file):
                self.log_status(f"Error: File konfigurasi tidak ditemukan.")
                return False

            with open(self.config_file, 'r') as f:
                config = json.load(f)

            updates = config.get('updates', [])
            if not updates:
                self.log_status("Tidak ada update yang dikonfigurasi.")
                return False

            self.log_status(f"Memproses {len(updates)} pembaruan...")
            success_count = 0

            for update in updates:
                filename = update.get('file')
                destination = update.get('destination')
                remote_hash = update.get('hash')

                if not filename or not destination:
                    self.log_status(f"Konfigurasi tidak lengkap: {update}")
                    continue

                # Cek hash file lokal jika ada untuk menghindari download ulang
                full_dest_path = os.path.join(self.base_dir, destination)
                if os.path.exists(full_dest_path) and remote_hash:
                    local_hash = self.calculate_file_hash(full_dest_path)
                    if local_hash == remote_hash:
                        self.log_status(
                            f"File {filename} sudah up-to-date (Hash match).")
                        success_count += 1
                        continue

                file_path = self.download_file(filename)
                if not file_path:
                    continue

                if self.apply_update(filename, destination):
                    success_count += 1

            if success_count == len(updates):
                self.log_status("Semua file berhasil diperbarui!")
                return True
            else:
                self.log_status(
                    f"Hanya {success_count}/{len(updates)} file yang berhasil diperbarui.")
                return False
        except Exception as e:
            self.log_status(f"Error: Gagal memproses update. ({e})")
            return False

# ==============================================================================
# Bagian GUI (Tkinter)
# ==============================================================================


class LoadingWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Memperbarui")
        self.overrideredirect(True)

        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()

        w = 250
        h = 100
        x = parent_x + (parent_w // 2) - (w // 2)
        y = parent_y + (parent_h // 2) - (h // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        self.config(bg="#ffffff", highlightthickness=1,
                    highlightbackground="#cccccc")
        self.attributes("-alpha", 0.9)
        self.attributes("-topmost", True)

        self.grab_set()

        label = ttk.Label(
            self,
            text="Memperbarui aplikasi...\nMohon tunggu.",
            font=("Segoe UI", 11),
            background="#ffffff",
            justify=tk.CENTER
        )
        label.pack(expand=True, pady=20)
        self.update()


class ClientGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ctect")
        self.geometry("400x500")
        self.resizable(False, False)
        self.configure(bg="#f0f2f5")  # Warna background modern

        # Style Configuration
        self.style = ttk.Style()
        self.style.theme_use('clam')

        # Configure Colors & Fonts
        self.style.configure("TFrame", background="#ffffff")
        self.style.configure("Main.TFrame", background="#f0f2f5")
        self.style.configure(
            "Card.TFrame", background="#ffffff", relief="flat")

        self.style.configure("TLabel", background="#ffffff",
                             foreground="#333333", font=("Segoe UI", 10))
        self.style.configure("Header.TLabel", background="#ffffff",
                             foreground="#1a73e8", font=("Segoe UI", 24, "bold"))
        self.style.configure("Status.TLabel", background="#f0f2f5",
                             foreground="#666666", font=("Segoe UI", 8))

        self.style.configure("TButton", font=(
            "Segoe UI", 10, "bold"), padding=10)
        self.style.map("TButton", background=[
                       ('active', '#1557b0')], foreground=[('active', 'white')])
        self.style.configure(
            "Primary.TButton", background="#1a73e8", foreground="white", borderwidth=0)
        self.style.configure("Icon.TButton", background="#f0f2f5", foreground="#555555", font=(
            "Segoe UI", 14), padding=0, borderwidth=0)

        self.update_client = UpdateClient(status_callback=self.update_status)
        self.server_ip = tk.StringVar()
        self.load_app_config()

        # Set icon aplikasi
        try:
            # Cek path resource (support PyInstaller --onefile)
            if hasattr(sys, '_MEIPASS'):
                icon_path = os.path.join(sys._MEIPASS, 'logo.ico')
            else:
                # Mode development / script
                base_dir = self.update_client.get_base_dir()
                icon_path = os.path.join(base_dir, 'logo.ico')
                # Fallback: Cek folder gambar jika tidak ada di root client
                if not os.path.exists(icon_path):
                    icon_path = os.path.join(os.path.dirname(
                        base_dir), 'gambar', 'logo.ico')

            if os.path.exists(icon_path):
                self.iconbitmap(icon_path)
        except Exception:
            pass

        self.create_widgets()

    def get_server_config_path(self):
        """Mendapatkan path ke file server.json milik app.exe"""
        return os.path.join(self.update_client.get_base_dir(), 'server.json')

    def load_app_config(self):
        """Memuat URL API dari server.json milik app.exe"""
        config_path = self.get_server_config_path()
        default_api_url = 'http://127.0.0.1:8000/api/'  # URL API default
        full_url = default_api_url

        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    data = json.load(f)
                    full_url = data.get('api_server_url', default_api_url)
            except (json.JSONDecodeError, IOError):
                pass

        self.api_base_url = full_url
        # Extract IP dari URL untuk ditampilkan
        try:
            if not full_url.startswith(('http://', 'https://')):
                full_url = 'http://' + full_url
            self.server_ip.set(urlparse(full_url).hostname or '127.0.0.1')
        except Exception:
            self.server_ip.set('127.0.0.1')

    def save_app_config(self):
        """Menyimpan URL API ke server.json milik app.exe"""
        config_path = self.get_server_config_path()
        data = {}
        # Baca data yang ada agar tidak menimpa pengaturan lain
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    data = json.load(f)
            except (json.JSONDecodeError, IOError):
                pass  # Akan membuat file baru jika gagal dibaca

        # Construct URL lengkap dari IP input
        ip_address = self.server_ip.get().strip()
        if not ip_address:
            messagebox.showwarning(
                "Peringatan", "IP server tidak boleh kosong.")
            return False

        current_base_url = getattr(
            self, 'api_base_url', 'http://127.0.0.1:8000/api/')
        parsed_base = urlparse(current_base_url)
        scheme = parsed_base.scheme or 'http'
        port = parsed_base.port
        if port is None:
            port = 443 if scheme == 'https' else 8000

        test_url = f"{scheme}://{ip_address}:{port}/test"

        # SSL Context untuk tes koneksi
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

        try:
            with urllib.request.urlopen(test_url, timeout=5, context=ctx) as response:
                if response.getcode() != 200:
                    raise ValueError(
                        f"Server merespons dengan status {response.getcode()}")
        except Exception as e:
            self.update_status(f"Tes koneksi gagal: {e}")
            messagebox.showerror(
                "Koneksi Gagal",
                f"Periksa IP server lalu coba lagi."
            )
            return False

        data['api_server_url'] = f"{scheme}://{ip_address}:{port}/api/"

        try:
            with open(config_path, 'w') as f:
                json.dump(data, f, indent=4)
            self.api_base_url = data['api_server_url']
            self.update_status(f"URL API disimpan: {data['api_server_url']}")
            messagebox.showinfo(
                "Disimpan", "URL API Server berhasil disimpan.")
            return True
        except IOError as e:
            self.update_status(f"Error menyimpan config: {e}")
            messagebox.showerror("Error", f"Gagal menyimpan konfigurasi:\n{e}")
            return False

    def create_widgets(self):
        # === Settings Button (Top Right) ===
        settings_btn = ttk.Button(
            self, text="⚙", style="Icon.TButton", command=self.open_settings, width=3)
        settings_btn.place(relx=1.0, rely=0.0, anchor="ne", x=-10, y=10)

        # === Login Card (Center) ===
        card_frame = ttk.Frame(self, style="Card.TFrame", padding=30)
        card_frame.place(relx=0.5, rely=0.5, anchor="center", width=320)

        # Logo / Header
        ttk.Label(card_frame, text="LOGIN", style="Header.TLabel",
                  anchor="center").pack(fill="x", pady=(0, 20))

        # Username
        ttk.Label(card_frame, text="Username").pack(fill="x", pady=(5, 0))
        self.user_entry = ttk.Entry(card_frame, font=("Segoe UI", 11))
        self.user_entry.pack(fill="x", pady=(0, 10), ipady=3)

        # Password
        ttk.Label(card_frame, text="Password").pack(fill="x", pady=(5, 0))
        self.pass_entry = ttk.Entry(
            card_frame, show="•", font=("Segoe UI", 11))
        self.pass_entry.pack(fill="x", pady=(0, 20), ipady=3)

        # Bind Enter key to login action
        self.user_entry.bind("<Return>", lambda event: self.do_login())
        self.pass_entry.bind("<Return>", lambda event: self.do_login())

        # Login Button
        login_btn = ttk.Button(card_frame, text="MASUK",
                               style="Primary.TButton", command=self.do_login)
        login_btn.pack(fill="x", pady=10, ipady=5)

        # === Status Bar (Bottom) ===
        self.status_label = ttk.Label(
            self, text="Siap.", style="Status.TLabel", anchor="center")
        self.status_label.pack(side="bottom", fill="x", pady=10)

    def open_settings(self):
        """Membuka jendela pengaturan"""
        settings_win = tk.Toplevel(self)
        settings_win.title("Pengaturan Koneksi")
        settings_win.geometry("400x250")
        settings_win.resizable(False, False)
        settings_win.configure(bg="white")

        # Set icon aplikasi
        try:
            # Cek path resource (support PyInstaller --onefile)
            if hasattr(sys, '_MEIPASS'):
                icon_path = os.path.join(sys._MEIPASS, 'logo.ico')
            else:
                # Mode development / script
                base_dir = self.update_client.get_base_dir()
                icon_path = os.path.join(base_dir, 'logo.ico')
                # Fallback: Cek folder gambar jika tidak ada di root client
                if not os.path.exists(icon_path):
                    icon_path = os.path.join(os.path.dirname(
                        base_dir), 'gambar', 'logo.ico')

            if os.path.exists(icon_path):
                settings_win.iconbitmap(icon_path)
        except Exception:
            pass

        # Center window
        x = self.winfo_x() + 50
        y = self.winfo_y() + 50
        settings_win.geometry(f"+{x}+{y}")

        frame = ttk.Frame(settings_win, padding=20, style="TFrame")
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="API Server IP:", font=(
            "Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))

        url_entry = ttk.Entry(
            frame, textvariable=self.server_ip, font=("Segoe UI", 10))
        url_entry.pack(fill="x", pady=(0, 15))

        def save_api_config_action():
            if self.save_app_config():
                settings_win.destroy()

        def check_update_action():
            # Langsung cek update, URL update sudah fixed
            settings_win.destroy()
            self.start_update_thread()

        ttk.Button(frame, text="Simpan Konfigurasi API",
                   command=save_api_config_action).pack(fill="x", pady=5)
        ttk.Button(frame, text="Cek Update & Perbaiki",
                   command=check_update_action).pack(fill="x", pady=5)

        # Menampilkan info server update yang fixed
        # ttk.Label(frame, text="Update Server: " + self.update_client.server_url, foreground="#888").pack(pady=(15,0))
        ttk.Label(frame, text="Versi Client: " +
                  self.update_client.client_version, foreground="#888").pack(pady=(5, 0))

    def do_login(self):
        """Login ke server API"""
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()

        if not username or not password:
            messagebox.showwarning(
                "Peringatan", "Username dan Password harus diisi.")
            return

        self.update_status("Sedang login...")
        base_url = getattr(
            self, 'api_base_url', f"http://{self.server_ip.get()}:8000/api/")
        if not base_url.endswith('/'):
            base_url += '/'
        api_url = f"{base_url}pegawai/login"

        try:
            data = json.dumps({"user_username": username,
                              "user_password": password}).encode('utf-8')
            req = urllib.request.Request(api_url, data=data, headers={
                                         'Content-Type': 'application/json'})

            with urllib.request.urlopen(req) as response:
                if response.getcode() == 200:
                    response_body = response.read().decode()
                    response_data = json.loads(response_body)

                    # Simpan response ke user.json
                    user_json_path = os.path.join(
                        self.update_client.get_base_dir(), 'user.json')
                    try:
                        with open(user_json_path, 'w') as f:
                            json.dump(response_data, f, indent=4)
                        self.update_status("Login berhasil! Sesi disimpan.")
                    except Exception as e:
                        messagebox.showwarning(
                            "Peringatan", f"Gagal menyimpan sesi login (user.json):\n{e}")

                    self.launch_app()
        except urllib.error.HTTPError as e:
            try:
                error_body = e.read().decode()
                error_json = json.loads(error_body)
                error_msg = error_json.get('error', 'Login gagal.')
            except:
                error_msg = f"HTTP Error {e.code}"
            self.update_status(f"Gagal: {error_msg}")
            messagebox.showerror("Login Gagal", error_msg)
        except Exception as e:
            self.update_status(f"Error koneksi: {e}")
            messagebox.showerror(
                "Error Koneksi", f"Tidak dapat terhubung ke server:\n{e}")

    def launch_app(self):
        """Luncurkan aplikasi app.exe"""
        self.update_status("Login berhasil. Menjalankan aplikasi...")
        app_path = os.path.join(self.update_client.get_base_dir(), 'app.exe')

        try:
            # Jalankan app.exe secara langsung
            subprocess.Popen([app_path])
            # Opsional: Tutup launcher setelah aplikasi jalan
            self.destroy()
        except FileNotFoundError:
            self.update_status(
                "Aplikasi tidak ditemukan. Memulai pembaruan otomatis...")
            messagebox.showinfo(
                "Informasi", "Aplikasi utama (app.exe) tidak ditemukan.\nSistem akan mencoba mengunduh dan memasangnya secara otomatis.")
            self.start_update_thread()
        except Exception as e:
            self.update_status(f"Error saat menjalankan app.exe: {e}")
            messagebox.showerror(
                "Error", f"Tidak dapat menjalankan app.exe:\n{e}")

    def start_update_thread(self):
        """Mulai proses update di thread terpisah agar GUI tidak freeze"""
        self.update_status("Memulai proses update...")
        thread = threading.Thread(target=self.run_update_logic)
        thread.daemon = True
        thread.start()

    def run_update_logic(self):
        """Logika untuk memeriksa dan menerapkan update. Dijalankan di thread."""
        if self.update_client.check_for_updates():
            # NOTE: Memanggil messagebox dari thread tidak direkomendasikan,
            # namun seringkali berfungsi di Windows.
            if messagebox.askyesno("Konfirmasi", "Update tersedia. Apakah Anda ingin mengunduh dan menerapkannya sekarang?"):

                # Tampilkan jendela loading dari main thread
                self.after(0, self._show_loading_window)

                try:
                    # 1. Download daftar file terlebih dahulu
                    if self.update_client.download_update_list():
                        # 2. Jika berhasil, proses semua update
                        self.update_client.process_all_updates()
                finally:
                    # Selalu tutup jendela loading, baik berhasil maupun gagal
                    self.after(0, self._hide_loading_window)
            else:
                self.update_status("Update dibatalkan oleh pengguna.")
        # Jika tidak ada update, status sudah di-log oleh check_for_updates

    def _show_loading_window(self):
        """Membuat dan menampilkan jendela loading."""
        self.loading_window = LoadingWindow(self)

    def _hide_loading_window(self):
        """Menyembunyikan dan menghancurkan jendela loading."""
        if hasattr(self, 'loading_window') and self.loading_window.winfo_exists():
            self.loading_window.destroy()

    def update_status(self, message):
        """Update status di Text widget dari thread manapun"""
        # Update label status bar
        self.after(0, lambda: self.status_label.config(text=message))


def main():
    """Fungsi utama untuk menjalankan GUI Client"""
    app = ClientGUI()
    app.mainloop()


if __name__ == '__main__':
    main()
