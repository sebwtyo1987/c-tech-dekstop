import tkinter as tk
from tkinter import messagebox
import threading
import urllib.request
import json
import time
import os
import sys

class ToastNotification(tk.Toplevel):
    """Custom Notification Library menggunakan Tkinter"""
    def __init__(self, master, title, message, duration=5000):
        super().__init__(master)
        self.overrideredirect(True) # Hilangkan border window
        
        # Konfigurasi Desain (Dark Mode Modern)
        bg_color = "#2b2b2b"
        fg_color = "#ffffff"
        accent_color = "#007acc" # Biru Modern
        
        self.config(bg=bg_color)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0) # Mulai transparan untuk animasi
        
        # Frame Utama
        container = tk.Frame(self, bg=bg_color, highlightthickness=1, highlightbackground="#444")
        container.pack(fill="both", expand=True)
        
        # Coba tampilkan logo aplikasi
        icon_path = None
        try:
            if hasattr(sys, '_MEIPASS'):
                icon_path = os.path.join(sys._MEIPASS, 'logo.png') # Notifikasi menggunakan .png
            else:
                icon_path = os.path.join(os.path.dirname(__file__), '../../gambar/logo.png') # Notifikasi menggunakan .png
        except Exception:
            pass

        try:
            if icon_path and os.path.exists(icon_path):
                # PhotoImage mendukung format PNG dan GIF.
                self.icon_image = tk.PhotoImage(file=icon_path)
                
                # Resize gambar jika terlalu besar (tanpa library PIL)
                # Target ukuran sekitar 48x48 pixel agar tidak menutupi teks
                img_w = self.icon_image.width()
                img_h = self.icon_image.height()
                target_size = 48
                
                if img_w > target_size or img_h > target_size:
                    # Hitung faktor pengecilan (integer only)
                    factor = max(img_w // target_size, img_h // target_size)
                    # Jika gambar hanya sedikit lebih besar (misal 64px vs 48px), paksa minimal 2x downscale
                    if factor < 2: factor = 2
                    self.icon_image = self.icon_image.subsample(factor, factor)

                icon_label = tk.Label(container, image=self.icon_image, bg=bg_color, padx=10, pady=10)
                icon_label.pack(side="left", fill="y")
            else:
                raise tk.TclError("Icon not found or unsupported format")
        except tk.TclError:
            # Fallback: Jika logo gagal dimuat, tampilkan strip aksen warna
            tk.Frame(container, bg=accent_color, width=5).pack(side="left", fill="y")
        
        # Konten Text
        content = tk.Frame(container, bg=bg_color, padx=15, pady=10)
        content.pack(side="left", fill="both", expand=True)
        
        tk.Label(content, text=title, font=("Segoe UI", 11, "bold"), fg=fg_color, bg=bg_color, anchor="w").pack(fill="x")
        tk.Label(content, text=message, font=("Segoe UI", 10), fg="#cccccc", bg=bg_color, anchor="w", wraplength=280, justify="left").pack(fill="x", pady=(2,0))
        
        # Tombol Close
        close_btn = tk.Label(container, text="×", font=("Arial", 14), fg="#888", bg=bg_color, cursor="hand2")
        close_btn.pack(side="right", anchor="n", padx=5, pady=2)
        close_btn.bind("<Button-1>", lambda e: self.close())
        
        # Posisi di Pojok Kanan Bawah Layar
        self.update_idletasks()
        w = 320
        h = max(self.winfo_reqheight(), 80)
        x = self.winfo_screenwidth() - w - 20
        y = self.winfo_screenheight() - h - 50
        self.geometry(f"{w}x{h}+{x}+{y}")
        
        # Animasi Fade In
        self.fade_in()
        self.after(duration, self.close)

    def fade_in(self):
        alpha = self.attributes("-alpha")
        if alpha < 1.0:
            self.attributes("-alpha", alpha + 0.1)
            self.after(20, self.fade_in)

    def close(self):
        alpha = self.attributes("-alpha")
        if alpha > 0:
            self.attributes("-alpha", alpha - 0.1)
            self.after(20, self.close)
        else:
            self.destroy()

def show_custom_notification(root, title, message):
    """Menampilkan notifikasi custom"""
    try:
        ToastNotification(root, title, message)
    except Exception:
        messagebox.showinfo(title, message)

def start_sse_listener(root):
    """Mendengarkan notifikasi push dari server"""
    def listen():
        url = "http://localhost:5000/api/events"
        while True:
            try:
                # Membuka koneksi stream
                with urllib.request.urlopen(url) as response:
                    for line in response:
                        line = line.decode('utf-8').strip()
                        if line.startswith("data: "):
                            payload = line[6:]
                            try:
                                data = json.loads(payload)
                                if data.get('active'):
                                    msg = data.get('message')
                                    # Update GUI dari thread terpisah
                                    root.after(0, lambda m=msg: show_custom_notification(root, "Pesan Server", m))
                            except:
                                pass
            except:
                time.sleep(5) # Retry jika koneksi gagal
    
    t = threading.Thread(target=listen, daemon=True)
    t.start()

def load_user_data():
    """Membaca data sesi dari user.json"""
    base_dir = ""
    if getattr(sys, 'frozen', False):
        # Saat dijalankan sebagai .exe, user.json ada di folder yang sama
        base_dir = os.path.dirname(sys.executable)
    else:
        # Saat development, asumsikan user.json ada di folder client
        # Path relatif dari app.py (server/updates) ke client/
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'client'))

    user_file = os.path.join(base_dir, 'user.json')
    if os.path.exists(user_file):
        try:
            with open(user_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            return None
    return None

def load_api_config():
    """Membaca konfigurasi API dari server.json"""
    base_dir = ""
    if getattr(sys, 'frozen', False):
        # Saat dijalankan sebagai .exe, server.json ada di folder yang sama
        base_dir = os.path.dirname(sys.executable)
    else:
        # Saat development, asumsikan server.json ada di folder yang sama dengan app.py
        base_dir = os.path.dirname(__file__)

    config_path = os.path.join(base_dir, 'server.json')

    if os.path.exists(config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f).get('api_server_url')
        except (json.JSONDecodeError, IOError):
            return None
    return None

def main():
    """Fungsi utama untuk menjalankan aplikasi GUI."""
    window = tk.Tk()
    window.title("Aplikasi Contoh (Diperbarui)")
    window.geometry("650x400")
    window.configure(bg="#e0ffe0") # Latar belakang hijau muda

    # Set icon aplikasi
    try:
        if hasattr(sys, '_MEIPASS'):
            icon_path = os.path.join(sys._MEIPASS, 'logo.ico')
        else:
            icon_path = os.path.join(os.path.dirname(__file__), '../../gambar/logo.ico')
            
        if os.path.exists(icon_path):
            window.iconbitmap(icon_path)
    except Exception:
        pass

    # Muat data user dan tampilkan pesan selamat datang
    user_data = load_user_data()
    welcome_text = "Selamat datang!"
    if user_data and 'user' in user_data and 'user_username' in user_data['user']:
        username = user_data['user']['user_username']
        welcome_text = f"Selamat datang, {username}!"

    welcome_label = tk.Label(
        window,
        text=welcome_text,
        font=("Segoe UI", 14, "bold"),
        pady=10,
        bg="#e0ffe0"
    )
    welcome_label.pack()

    # Muat konfigurasi API dan tampilkan
    api_url = load_api_config()
    api_url_text = f"API Server: {api_url}" if api_url else "API Server: Belum dikonfigurasi"
    api_label = tk.Label(
        window,
        text=api_url_text,
        font=("Segoe UI", 9, "italic"),
        pady=2,
        bg="#e0ffe0"
    )
    api_label.pack()

    # Label untuk menampilkan versi
    version_label = tk.Label(
        window,
        text="Aplikasi v1.0.0",
        font=("Arial", 16, "bold"),
        pady=20,
        bg="#e0ffe0"
    )
    version_label.pack()

    # Label untuk deskripsi
    description_label = tk.Label(
        window,
        text="Aplikasi telah berhasil di-update!",
        font=("Arial", 10, "italic"),
        bg="#e0ffe0"
    )
    description_label.pack()

    # Mulai listener notifikasi
    start_sse_listener(window)

    # Menjalankan main loop
    window.mainloop()

if __name__ == '__main__':
    main()
