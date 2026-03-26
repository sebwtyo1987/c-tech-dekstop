import os
import sys
import json
import time
import threading
import urllib.request
import hashlib
from datetime import datetime
from urllib.parse import urljoin
import tkinter as tk
from tkinter import ttk, messagebox

try:
    from pergudangan.master_data import MasterDataPage
    from pembelian.pembelian import PembelianPage
except ModuleNotFoundError:
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    from pergudangan.master_data import MasterDataPage
    from pembelian.pembelian import PembelianPage


class TopNotification(tk.Toplevel):
    def __init__(self, master, title, body, logo_path=None, duration=5000, offset_y=0):
        super().__init__(master)
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)

        bg_color = "#0f172a"
        border_color = "#22314f"
        title_color = "#e2e8f0"
        body_color = "#cbd5e1"
        accent_color = "#38bdf8"

        container = tk.Frame(
            self,
            bg=bg_color,
            highlightthickness=1,
            highlightbackground=border_color,
            padx=4,
            pady=4,
        )
        container.pack(fill="both", expand=True)

        icon_frame = tk.Frame(container, bg=bg_color)
        icon_frame.pack(side="left", fill="y")
        if logo_path and os.path.exists(logo_path):
            try:
                self.logo_image = tk.PhotoImage(file=logo_path)
                if self.logo_image.width() > 32 or self.logo_image.height() > 32:
                    factor = max(self.logo_image.width() // 32, self.logo_image.height() // 32, 1)
                    self.logo_image = self.logo_image.subsample(factor, factor)
                tk.Label(icon_frame, image=self.logo_image, bg=bg_color).pack(padx=(1, 4), pady=1)
            except tk.TclError:
                tk.Frame(icon_frame, bg=accent_color, width=4).pack(fill="y", padx=(1, 4))
        else:
            tk.Frame(icon_frame, bg=accent_color, width=4).pack(fill="y", padx=(1, 4))

        text_frame = tk.Frame(container, bg=bg_color)
        text_frame.pack(side="left", fill="both", expand=True)
        tk.Label(
            text_frame,
            text=title,
            bg=bg_color,
            fg=title_color,
            font=("Segoe UI", 10, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            text_frame,
            text=body,
            bg=bg_color,
            fg=body_color,
            font=("Segoe UI", 9),
            wraplength=420,
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(1, 0))

        close_btn = tk.Label(
            container,
            text="x",
            bg=bg_color,
            fg="#94a3b8",
            font=("Segoe UI", 10, "bold"),
            cursor="hand2",
        )
        close_btn.pack(side="right", anchor="n", padx=(4, 1))
        close_btn.bind("<Button-1>", lambda _event: self.close())

        self.update_idletasks()
        width = max(self.winfo_reqwidth(), 460)
        height = max(self.winfo_reqheight(), 64)
        screen_w = self.winfo_screenwidth()
        x = (screen_w // 2) - (width // 2)
        y = 28 + offset_y
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.fade_in()
        self.after(duration, self.close)

    def fade_in(self):
        alpha = float(self.attributes("-alpha"))
        if alpha < 1.0:
            self.attributes("-alpha", min(alpha + 0.1, 1.0))
            self.after(20, self.fade_in)

    def close(self):
        alpha = float(self.attributes("-alpha"))
        if alpha > 0.0:
            self.attributes("-alpha", max(alpha - 0.1, 0.0))
            self.after(20, self.close)
        else:
            self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Ctech App")
        self.configure(bg="#dfe8f6")
        self.state("zoomed")
        self.base_dir = os.path.dirname(sys.executable) if getattr(
            sys, "frozen", False) else os.path.dirname(__file__)
        self.logo_png_path = os.path.join(self.base_dir, "gambar", "logo.png")
        self.api_base_url = self.load_api_base_url()
        self.messages_file_path = os.path.join(self.base_dir, "pesan_events.json")
        self.sse_running = True
        self.active_notifications = []
        self.seen_notification_keys = set()
        self.seen_notification_order = []
        self.max_seen_notifications = 200
        self.message_events = self._load_message_events()
        self._seed_seen_notifications_from_history()

        self._set_window_icon()

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Topbar.TFrame", background="#e8eef8", relief="raised")
        style.configure("Content.TFrame", background="#f7f9fc")
        style.configure(
            "TopMenu.TButton",
            font=("Segoe UI", 9),
            padding=(4, 0),
            relief="flat",
            background="#e8eef8",
            foreground="#1f2a44",
            borderwidth=0,
        )
        style.map(
            "TopMenu.TButton",
            background=[("active", "#d2deef"), ("pressed", "#c4d4ea")],
            foreground=[("active", "#14213d")],
        )
        style.configure(
            "TopMenuHover.TButton",
            font=("Segoe UI", 9),
            padding=(4, 0),
            relief="flat",
            background="#d2deef",
            foreground="#14213d",
            borderwidth=0,
        )

        root_container = ttk.Frame(self)
        root_container.pack(fill="both", expand=True)

        topbar = ttk.Frame(root_container, style="Topbar.TFrame", height=24)
        topbar.pack(side="top", fill="x")
        topbar.pack_propagate(False)

        self.content_container = ttk.Frame(root_container, style="Content.TFrame")
        self.content_container.pack(side="top", fill="both", expand=True)

        self._add_topbar_logo(topbar)

        self.create_menu_button(
            topbar, "Dashboard", lambda: self.show_page("dashboard")
        ).pack(side="left", padx=(2, 1), pady=1)
        self.create_menu_button(
            topbar, "Pembayaran", lambda: self.show_page("pembayaran")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            topbar, "Pergudangan", lambda: self.show_page("pergudangan")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            topbar, "Pembelian", lambda: self.show_page("pembelian")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            topbar, "Penjualan", lambda: self.show_page("penjualan")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            topbar, "Pesan", lambda: self.show_page("pesan")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            topbar, "Setting", lambda: self.show_page("setting")
        ).pack(side="left", padx=1, pady=1)
        self.create_user_menu(topbar)

        self.pages = {}
        for key in ("dashboard", "pembayaran", "pergudangan", "pembelian", "penjualan", "pesan", "setting"):
            page = ttk.Frame(self.content_container, style="Content.TFrame")
            self.pages[key] = page
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
        self._init_pergudangan_page()
        self._init_pembelian_page()
        self._init_pesan_page()

        self.show_page("dashboard")
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.start_sse_listener()

    def show_page(self, page_name):
        page = self.pages.get(page_name)
        if page:
            page.tkraise()
        if page_name == "pergudangan":
            active_submenu = getattr(self, "pergudangan_active_submenu", "barang")
            component_map = {
                "barang": "barang_page_component",
                "kategori": "kategori_page_component",
                "suplier": "suplier_page_component",
                "customer": "customer_page_component",
            }
            component_attr = component_map.get(active_submenu)
            if component_attr and hasattr(self, component_attr):
                component = getattr(self, component_attr)
                if hasattr(component, "on_show"):
                    component.on_show()
        if page_name == "pembelian" and hasattr(self, "pembelian_page_component"):
            self.pembelian_page_component.on_show()

    def create_menu_button(self, parent, text, command):
        button = ttk.Button(parent, text=text, style="TopMenu.TButton", command=command)
        button.bind("<Enter>", lambda event: button.configure(style="TopMenuHover.TButton"))
        button.bind("<Leave>", lambda event: button.configure(style="TopMenu.TButton"))
        return button

    def _set_window_icon(self):
        icon_ico_path = os.path.join(self.base_dir, "gambar", "logo.ico")
        if os.path.exists(icon_ico_path):
            try:
                self.iconbitmap(icon_ico_path)
            except Exception:
                pass

    def _add_topbar_logo(self, parent):
        if os.path.exists(self.logo_png_path):
            try:
                self.logo_image = tk.PhotoImage(file=self.logo_png_path)
                tk.Label(parent, image=self.logo_image, bg="#e8eef8").pack(
                    side="left", padx=(2, 1), pady=0
                )
            except Exception:
                pass

    def create_user_menu(self, parent):
        user_btn = tk.Menubutton(
            parent,
            text="User",
            font=("Segoe UI", 9),
            bg="#e8eef8",
            fg="#1f2a44",
            activebackground="#d2deef",
            activeforeground="#14213d",
            relief="flat",
            bd=0,
            padx=4,
            pady=0,
            highlightthickness=0,
        )
        user_btn.pack(side="right", padx=(1, 2), pady=0)

        user_menu = tk.Menu(user_btn, tearoff=0)
        user_menu.add_command(label="Setting", command=self.open_setting)
        user_menu.add_separator()
        user_menu.add_command(label="Logout", command=self.logout)
        user_btn.config(menu=user_menu)

    def open_setting(self):
        self.show_page("setting")

    def logout(self):
        if messagebox.askyesno("Logout", "Yakin ingin logout?"):
            self.on_close()
            return

    def on_close(self):
        self.sse_running = False
        self.destroy()

    def load_api_base_url(self):
        config_path = os.path.join(self.base_dir, "server.json")
        if not os.path.exists(config_path):
            return None
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data.get("api_server_url")
        except (json.JSONDecodeError, OSError):
            return None

    def build_events_url(self):
        if not self.api_base_url:
            return None
        base_url = self.api_base_url if self.api_base_url.endswith("/") else self.api_base_url + "/"
        return urljoin(base_url, "events")

    def start_sse_listener(self):
        events_url = self.build_events_url()
        if not events_url:
            return

        def listen():
            while self.sse_running:
                try:
                    with urllib.request.urlopen(events_url, timeout=30) as response:
                        for raw_line in response:
                            if not self.sse_running:
                                return
                            line = raw_line.decode("utf-8", errors="ignore").strip()
                            if not line.startswith("data: "):
                                continue
                            payload = line[6:]
                            title = "Notifikasi"
                            body = payload
                            dedupe_key = self._build_notification_key(payload)
                            raw_json = None
                            try:
                                data = json.loads(payload)
                                raw_json = data
                                event_data = data.get("data") if isinstance(data.get("data"), dict) else data
                                if event_data.get("active") is False:
                                    continue
                                notif_type = event_data.get("type")
                                if isinstance(notif_type, str) and notif_type.strip():
                                    title = notif_type.strip().capitalize()
                                title = (
                                    event_data.get("title")
                                    or event_data.get("tittle")
                                    or data.get("title")
                                    or data.get("tittle")
                                    or title
                                )
                                body = (
                                    event_data.get("message")
                                    or data.get("message")
                                    or event_data.get("body")
                                    or data.get("body")
                                    or payload
                                )
                                dedupe_key = self._build_notification_key(payload, data)
                            except json.JSONDecodeError:
                                data = None
                                raw_json = None
                            if self._is_duplicate_notification(dedupe_key):
                                continue
                            self.after(
                                0,
                                lambda t=title, b=body, p=payload, d=data, r=raw_json: self.handle_sse_notification(t, b, p, d, r),
                            )
                except Exception:
                    if self.sse_running:
                        time.sleep(5)

        threading.Thread(target=listen, daemon=True).start()

    def show_top_notification(self, title, body):
        self.active_notifications = [n for n in self.active_notifications if n.winfo_exists()]
        offset_y = len(self.active_notifications) * 72
        notification = TopNotification(
            self,
            title=title,
            body=body,
            logo_path=self.logo_png_path,
            duration=5000,
            offset_y=offset_y,
        )
        notification.bind("<Destroy>", lambda _event: self._cleanup_notifications())
        self.active_notifications.append(notification)

    def _cleanup_notifications(self):
        self.active_notifications = [n for n in self.active_notifications if n.winfo_exists()]

    def _build_notification_key(self, payload, data=None):
        if isinstance(data, dict):
            event_data = data.get("data") if isinstance(data.get("data"), dict) else {}
            source = event_data if event_data else data
            if source.get("id") is not None:
                return f"id:{source.get('id')}"
            if source.get("_id") is not None:
                return f"_id:{source.get('_id')}"
            if source.get("uuid") is not None:
                return f"uuid:{source.get('uuid')}"
            canonical = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        else:
            canonical = payload
        digest = hashlib.sha256(canonical.encode("utf-8", errors="ignore")).hexdigest()
        return f"hash:{digest}"

    def _is_duplicate_notification(self, key):
        if key in self.seen_notification_keys:
            return True
        self.seen_notification_keys.add(key)
        self.seen_notification_order.append(key)
        if len(self.seen_notification_order) > self.max_seen_notifications:
            oldest = self.seen_notification_order.pop(0)
            self.seen_notification_keys.discard(oldest)
        return False

    def handle_sse_notification(self, title, body, payload, data, raw_json):
        self._append_message_event(title, body, payload, data, raw_json)
        self.show_top_notification(title, body)

    def _load_message_events(self):
        if not os.path.exists(self.messages_file_path):
            return []
        try:
            with open(self.messages_file_path, "r", encoding="utf-8") as f:
                events = json.load(f)
            if isinstance(events, list):
                return events
            return []
        except (json.JSONDecodeError, OSError):
            return []

    def _save_message_events(self):
        try:
            with open(self.messages_file_path, "w", encoding="utf-8") as f:
                json.dump(self.message_events, f, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def _extract_event_time(self, data):
        if isinstance(data, dict):
            nested = data.get("data") if isinstance(data.get("data"), dict) else {}
            source = nested if nested else data
            for key in ("created_at", "timestamp", "time", "date"):
                value = source.get(key)
                if isinstance(value, str) and value.strip():
                    return value.strip()
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def _append_message_event(self, title, body, payload, data, raw_json):
        event = {
            "time": self._extract_event_time(data),
            "title": title,
            "body": body,
            "payload": payload,
            "raw_response": raw_json if isinstance(raw_json, dict) else None,
        }
        self.message_events.insert(0, event)
        if len(self.message_events) > 500:
            self.message_events = self.message_events[:500]
        self._save_message_events()
        self._refresh_pesan_table()

    def _seed_seen_notifications_from_history(self):
        for event in self.message_events:
            if not isinstance(event, dict):
                continue
            raw_response = event.get("raw_response")
            if isinstance(raw_response, dict):
                event_data = raw_response.get("data") if isinstance(raw_response.get("data"), dict) else raw_response
                event_id = event_data.get("id")
                if event_id is not None:
                    key = f"id:{event_id}"
                    if key not in self.seen_notification_keys:
                        self.seen_notification_keys.add(key)
                        self.seen_notification_order.append(key)
    # halaman pesan 
    def _init_pesan_page(self):
        pesan_page = self.pages.get("pesan")
        if not pesan_page:
            return

        content = ttk.Frame(pesan_page, style="Content.TFrame", padding=0)
        content.pack(fill="both", expand=True)

        columns = ("time", "title", "body")
        self.pesan_table = ttk.Treeview(content, columns=columns, show="headings")
        self.pesan_table.heading("time", text="Waktu")
        self.pesan_table.heading("title", text="Judul")
        self.pesan_table.heading("body", text="Pesan")
        self.pesan_table.column("time", width=170, anchor="w")
        self.pesan_table.column("title", width=160, anchor="w")
        self.pesan_table.column("body", width=980, anchor="w")

        scrollbar = ttk.Scrollbar(content, orient="vertical", command=self.pesan_table.yview)
        self.pesan_table.configure(yscrollcommand=scrollbar.set)
        self.pesan_table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._refresh_pesan_table()

    def _refresh_pesan_table(self):
        if not hasattr(self, "pesan_table"):
            return
        for item in self.pesan_table.get_children():
            self.pesan_table.delete(item)
        for event in self.message_events:
            self.pesan_table.insert(
                "",
                "end",
                values=(
                    event.get("time", ""),
                    event.get("title", ""),
                    event.get("body", ""),
                ),
            )

    def _init_pergudangan_page(self):
        pergudangan_page = self.pages.get("pergudangan")
        if not pergudangan_page:
            return
        container = ttk.Frame(pergudangan_page, style="Content.TFrame")
        container.pack(fill="both", expand=True)

        subbar = ttk.Frame(container, style="Topbar.TFrame", height=24)
        subbar.pack(side="top", fill="x")
        subbar.pack_propagate(False)

        content = ttk.Frame(container, style="Content.TFrame")
        content.pack(side="top", fill="both", expand=True)

        self.pergudangan_subpages = {}
        for key in ("barang", "kategori", "suplier", "customer"):
            frame = ttk.Frame(content, style="Content.TFrame")
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.pergudangan_subpages[key] = frame

        self.create_menu_button(
            subbar, "Barang", lambda: self._show_pergudangan_subpage("barang")
        ).pack(side="left", padx=(2, 1), pady=1)
        self.create_menu_button(
            subbar, "Kategori", lambda: self._show_pergudangan_subpage("kategori")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            subbar, "Suplier", lambda: self._show_pergudangan_subpage("suplier")
        ).pack(side="left", padx=1, pady=1)
        self.create_menu_button(
            subbar, "Customer", lambda: self._show_pergudangan_subpage("customer")
        ).pack(side="left", padx=1, pady=1)

        self.barang_page_component = MasterDataPage(
            parent=self.pergudangan_subpages["barang"],
            api_base_url=self.api_base_url,
            base_dir=self.base_dir,
            title="Master Barang",
            endpoint="produk",
            singular_label="Barang",
            id_keys=["produk_id", "id"],
            name_keys=["produk_nama", "nama_produk", "nama"],
            search_endpoint="produk/search",
            code_keys=["produk_kode", "kode_produk", "kode"],
            payload_name_key="produk_nama",
            payload_code_key="produk_kode",
        )

        self.kategori_page_component = MasterDataPage(
            parent=self.pergudangan_subpages["kategori"],
            api_base_url=self.api_base_url,
            base_dir=self.base_dir,
            title="Master Kategori",
            endpoint="kategori",
            singular_label="Kategori",
            id_keys=["kategori_id", "id"],
            name_keys=["kategori", "kategori_nama", "nama"],
            search_endpoint="kategori/search",
            code_keys=[],
            payload_name_key="kategori",
        )
        self.suplier_page_component = MasterDataPage(
            parent=self.pergudangan_subpages["suplier"],
            api_base_url=self.api_base_url,
            base_dir=self.base_dir,
            title="Master Suplier",
            endpoint="suplier",
            singular_label="Suplier",
            id_keys=["suplier_id", "id"],
            name_keys=["suplier_nama", "nama"],
            search_endpoint="suplier/search",
            code_keys=["suplier_code", "kode"],
            payload_name_key="suplier_nama",
            payload_code_key="suplier_code",
        )
        self.customer_page_component = MasterDataPage(
            parent=self.pergudangan_subpages["customer"],
            api_base_url=self.api_base_url,
            base_dir=self.base_dir,
            title="Master Customer",
            endpoint="customer",
            singular_label="Customer",
            id_keys=["customer_id", "id"],
            name_keys=["customer_nama", "nama"],
            search_endpoint="customer/search",
            code_keys=["customer_code", "kode"],
            payload_name_key="customer_nama",
            payload_code_key="customer_code",
        )
        self._show_pergudangan_subpage("barang")

    def _show_pergudangan_subpage(self, key):
        page = self.pergudangan_subpages.get(key)
        if not page:
            return
        self.pergudangan_active_submenu = key
        page.tkraise()
        component_map = {
            "barang": "barang_page_component",
            "kategori": "kategori_page_component",
            "suplier": "suplier_page_component",
            "customer": "customer_page_component",
        }
        component_attr = component_map.get(key)
        if component_attr and hasattr(self, component_attr):
            component = getattr(self, component_attr)
            if hasattr(component, "on_show"):
                component.on_show()

    def _init_pembelian_page(self):
        pembelian_page = self.pages.get("pembelian")
        if not pembelian_page:
            return
        self.pembelian_page_component = PembelianPage(
            parent=pembelian_page,
            api_base_url=self.api_base_url,
            base_dir=self.base_dir,
        )


def main():
    if getattr(sys, "frozen", False):
        base_dir = os.path.dirname(sys.executable)
    else:
        base_dir = os.path.dirname(__file__)

    server_json_path = os.path.join(base_dir, "server.json")
    user_json_path = os.path.join(base_dir, "user.json")

    if not (os.path.exists(server_json_path) and os.path.exists(user_json_path)):
        root = tk.Tk()
        root.withdraw()
        try:
            icon_path = os.path.join(base_dir, "gambar", "logo.ico")
            if os.path.exists(icon_path):
                root.iconbitmap(icon_path)
        except Exception:
            pass
        messagebox.showwarning("Peringatan", "anda harus login dulu")
        root.destroy()
        return

    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
