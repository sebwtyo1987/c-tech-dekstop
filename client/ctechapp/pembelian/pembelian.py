import json
import os
import threading
import urllib.error
import urllib.request
from datetime import datetime
from urllib.parse import urlencode, urljoin
import tkinter as tk
from tkinter import ttk, messagebox


class PembelianPage:
    def __init__(self, parent, api_base_url, base_dir):
        self.parent = parent
        self.api_base_url = api_base_url
        self.base_dir = base_dir
        self.token = self._load_token()
        self.user_id = self._load_user_id()

        self.loaded_once = False
        self.is_saving = False
        self.selected_invoice_id = None

        self.suppliers = []
        self.products = []
        self.selected_supplier = None
        self.items = []

        self.invoice_rows = []
        self.invoice_filtered = []
        self.invoice_page = 1
        self.invoice_page_size = 20
        self.invoice_pages = 1
        self._invoice_filter_after = None

        self._build_ui()
        self.reset_form()

    def _build_ui(self):
        style = ttk.Style()
        style.configure("PembelianAction.TButton", font=("Segoe UI", 9, "bold"), padding=(8, 2))

        self.main = ttk.Frame(self.parent, style="Content.TFrame")
        self.main.pack(fill="both", expand=True)

        sub = ttk.Frame(self.main, style="Topbar.TFrame", height=30)
        sub.pack(fill="x")
        sub.pack_propagate(False)

        self.btn_menu_baru = self._create_submenu_button(
            sub, "Pembelian Baru", self.show_pembelian_baru
        )
        self.btn_menu_baru.pack(side="left", padx=(2, 1), pady=2)

        self.btn_menu_invoice = self._create_submenu_button(
            sub, "Invoice Pembelian", self.show_invoice
        )
        self.btn_menu_invoice.pack(side="left", padx=1, pady=2)

        self.top_actions = ttk.Frame(self.main, style="Topbar.TFrame", height=34)
        self.top_actions.pack(fill="x")
        self.top_actions.pack_propagate(False)

        ttk.Button(self.top_actions, text="Baru", style="PembelianAction.TButton", command=self.reset_form).pack(
            side="left", padx=1, pady=3
        )
        ttk.Button(self.top_actions, text="Cari Suplier", style="PembelianAction.TButton", command=self.open_supplier_modal).pack(
            side="left", padx=1, pady=3
        )
        ttk.Button(self.top_actions, text="Cari Barang", style="PembelianAction.TButton", command=self.open_product_modal).pack(
            side="left", padx=1, pady=3
        )

        self.content = ttk.Frame(self.main, style="Content.TFrame")
        self.content.pack(fill="both", expand=True)

        self.page_baru = ttk.Frame(self.content, style="Content.TFrame")
        self.page_invoice = ttk.Frame(self.content, style="Content.TFrame")
        self.page_baru.place(relx=0, rely=0, relwidth=1, relheight=1)
        self.page_invoice.place(relx=0, rely=0, relwidth=1, relheight=1)

        self._build_pembelian_baru_page()
        self._build_invoice_page()
        self.show_pembelian_baru()

    def _build_pembelian_baru_page(self):
        form = ttk.Frame(self.page_baru, style="Content.TFrame")
        form.pack(fill="x")

        self.nomor_var = tk.StringVar()
        self.tanggal_var = tk.StringVar()
        self.supplier_var = tk.StringVar()
        self.gudang_var = tk.StringVar(value=str(self.user_id))
        self.diskon_var = tk.StringVar(value="0")
        self.ppn_var = tk.StringVar(value="11")

        ttk.Label(form, text="Nomor").grid(row=0, column=0, sticky="w", padx=2, pady=2)
        ttk.Entry(form, textvariable=self.nomor_var).grid(row=0, column=1, sticky="ew", padx=2, pady=2)

        ttk.Label(form, text="Tanggal").grid(row=0, column=2, sticky="w", padx=2, pady=2)
        ttk.Entry(form, textvariable=self.tanggal_var).grid(row=0, column=3, sticky="ew", padx=2, pady=2)

        ttk.Label(form, text="Suplier").grid(row=1, column=0, sticky="w", padx=2, pady=2)
        ttk.Entry(form, textvariable=self.supplier_var, state="readonly").grid(
            row=1, column=1, sticky="ew", padx=2, pady=2
        )

        ttk.Label(form, text="Gudang ID").grid(row=1, column=2, sticky="w", padx=2, pady=2)
        ttk.Entry(form, textvariable=self.gudang_var, state="readonly", width=12).grid(
            row=1, column=3, sticky="w", padx=2, pady=2
        )

        ttk.Label(form, text="Diskon Invoice (%)").grid(row=2, column=0, sticky="w", padx=2, pady=2)
        self.diskon_entry = ttk.Entry(form, textvariable=self.diskon_var, width=10)
        self.diskon_entry.grid(row=2, column=1, sticky="w", padx=2, pady=2)

        ttk.Label(form, text="PPN (%)").grid(row=2, column=2, sticky="w", padx=2, pady=2)
        self.ppn_entry = ttk.Entry(form, textvariable=self.ppn_var, width=10)
        self.ppn_entry.grid(row=2, column=3, sticky="w", padx=2, pady=2)

        self.diskon_entry.bind("<KeyRelease>", self._on_invoice_calc_input)
        self.ppn_entry.bind("<KeyRelease>", self._on_invoice_calc_input)
        self.diskon_entry.bind("<FocusOut>", self._on_invoice_calc_input)
        self.ppn_entry.bind("<FocusOut>", self._on_invoice_calc_input)

        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        table_wrap = ttk.Frame(self.page_baru, style="Content.TFrame")
        table_wrap.pack(fill="both", expand=True)

        columns = ("id", "nama", "harga", "jumlah", "diskon", "total", "expired", "aksi")
        self.item_table = ttk.Treeview(table_wrap, columns=columns, show="headings")

        table_cfg = [
            ("id", "Produk ID", 90),
            ("nama", "Nama", 430),
            ("harga", "Harga", 140),
            ("jumlah", "Jumlah", 90),
            ("diskon", "Diskon %", 90),
            ("total", "Total", 150),
            ("expired", "Expired", 120),
            ("aksi", "Aksi", 90),
        ]

        for key, title, width in table_cfg:
            self.item_table.heading(key, text=title)
            self.item_table.column(key, width=width, anchor="w")

        self.item_table.pack(side="left", fill="both", expand=True)
        self.item_table.bind("<Button-1>", self._on_item_single_click)
        self.item_table.bind("<Double-1>", self._on_item_double_click)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.item_table.yview)
        self.item_table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        footer = ttk.Frame(self.page_baru, style="Content.TFrame", height=36)
        footer.pack(fill="x")
        footer.pack_propagate(False)

        self.sub_total_var = tk.StringVar(value="Rp 0")
        self.diskon_nominal_var = tk.StringVar(value="Rp 0")
        self.ppn_nominal_var = tk.StringVar(value="Rp 0")
        self.total_var = tk.StringVar(value="Rp 0")

        ttk.Label(footer, text="Sub Total:").pack(side="left", padx=(2, 1))
        ttk.Label(footer, textvariable=self.sub_total_var).pack(side="left", padx=(0, 8))
        ttk.Label(footer, text="Diskon:").pack(side="left", padx=(0, 1))
        ttk.Label(footer, textvariable=self.diskon_nominal_var).pack(side="left", padx=(0, 8))
        ttk.Label(footer, text="PPN:").pack(side="left", padx=(0, 1))
        ttk.Label(footer, textvariable=self.ppn_nominal_var).pack(side="left", padx=(0, 8))
        ttk.Label(footer, text="Total:").pack(side="left", padx=(0, 1))
        ttk.Label(footer, textvariable=self.total_var, font=("Segoe UI", 9, "bold")).pack(side="left")

        self.btn_simpan = ttk.Button(
            footer,
            text="Simpan",
            style="PembelianAction.TButton",
            command=self.create_pembelian,
        )
        self.btn_simpan.pack(side="right", padx=(2, 6))

    def _build_invoice_page(self):
        head = ttk.Frame(self.page_invoice, style="Content.TFrame", height=34)
        head.pack(fill="x")
        head.pack_propagate(False)

        self.invoice_search_var = tk.StringVar()
        search_entry = ttk.Entry(head, textvariable=self.invoice_search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(2, 1), pady=3)
        search_entry.bind("<KeyRelease>", self._on_invoice_filter_realtime)

        ttk.Button(head, text="Refresh", style="PembelianAction.TButton", command=self.load_invoices).pack(
            side="left", padx=1, pady=3
        )

        body = ttk.Frame(self.page_invoice, style="Content.TFrame")
        body.pack(fill="both", expand=True)

        columns = ("id", "nomor", "tanggal", "suplier", "sub_total", "diskon", "ppn", "total")
        self.invoice_table = ttk.Treeview(body, columns=columns, show="headings")

        cfg = [
            ("id", "ID", 70),
            ("nomor", "Nomor", 180),
            ("tanggal", "Tanggal", 120),
            ("suplier", "Suplier", 260),
            ("sub_total", "Sub Total", 130),
            ("diskon", "Diskon", 110),
            ("ppn", "PPN", 110),
            ("total", "Total", 140),
        ]

        for key, title, width in cfg:
            self.invoice_table.heading(key, text=title)
            self.invoice_table.column(key, width=width, anchor="w")

        self.invoice_table.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(body, orient="vertical", command=self.invoice_table.yview)
        self.invoice_table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        self.invoice_menu = tk.Menu(self.invoice_table, tearoff=0)
        self.invoice_menu.add_command(label="Edit", command=self.edit_selected_invoice)
        self.invoice_menu.add_command(label="Hapus", command=self.delete_selected_invoice)
        self.invoice_table.bind("<Button-3>", self._on_invoice_right_click)
        self.invoice_table.bind("<Double-1>", lambda _e: self.edit_selected_invoice())

        pager = ttk.Frame(self.page_invoice, style="Content.TFrame", height=34)
        pager.pack(fill="x")
        pager.pack_propagate(False)

        ttk.Button(pager, text="Sebelumnya", style="PembelianAction.TButton", command=self.invoice_prev_page).pack(
            side="left", padx=2, pady=3
        )
        ttk.Button(pager, text="Sesudahnya", style="PembelianAction.TButton", command=self.invoice_next_page).pack(
            side="right", padx=2, pady=3
        )

        self.invoice_page_var = tk.StringVar(value="Page 1 / 1")
        ttk.Label(pager, textvariable=self.invoice_page_var).pack(side="left", padx=8)

    def _set_window_icon(self, window):
        icon_path = os.path.join(self.base_dir, "gambar", "logo.ico")
        try:
            if window and window.winfo_exists() and os.path.exists(icon_path):
                window.iconbitmap(icon_path)
        except Exception:
            pass

    def _create_submenu_button(self, parent, text, command):
        btn = ttk.Button(parent, text=text, style="TopMenu.TButton", command=command)
        btn.bind("<Enter>", lambda _event: btn.configure(style="TopMenuHover.TButton"))
        btn.bind("<Leave>", lambda _event: btn.configure(style="TopMenu.TButton"))
        return btn

    def _load_token(self):
        user_path = os.path.join(self.base_dir, "user.json")
        try:
            with open(user_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            token = data.get("token")
            return token.strip() if isinstance(token, str) and token.strip() else None
        except Exception:
            return None

    def _load_user_id(self):
        user_path = os.path.join(self.base_dir, "user.json")
        try:
            with open(user_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            uid = data.get("user_id")
            if uid is None and isinstance(data.get("user"), dict):
                uid = data.get("user", {}).get("user_id")
            return int(uid) if uid is not None else 0
        except Exception:
            return 0

    def _request_json(self, method, endpoint, params=None, payload=None):
        if not self.api_base_url:
            raise RuntimeError("API belum dikonfigurasi")

        base = self.api_base_url if self.api_base_url.endswith("/") else self.api_base_url + "/"
        url = urljoin(base, endpoint)
        if params:
            url = f"{url}?{urlencode(params)}"

        body = None
        if payload is not None:
            body = json.dumps(payload).encode("utf-8")

        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"

        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                raw = resp.read().decode("utf-8", errors="ignore")
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raw = e.read().decode("utf-8", errors="ignore") if hasattr(e, "read") else ""
            msg = str(e)
            if raw:
                try:
                    obj = json.loads(raw)
                    if isinstance(obj, dict) and obj.get("message"):
                        msg = str(obj.get("message"))
                    else:
                        msg = raw
                except Exception:
                    msg = raw
            raise RuntimeError(msg)

    def _to_float(self, value):
        try:
            if isinstance(value, str):
                value = value.replace("Rp", "").replace(".", "").replace(",", ".").strip()
            return float(value)
        except Exception:
            return 0.0

    def _to_int(self, value):
        try:
            return int(round(self._to_float(value)))
        except Exception:
            return 0

    def _format_rupiah(self, value):
        amount = self._to_int(value)
        return f"Rp {amount:,}".replace(",", ".")

    def on_show(self):
        if not self.loaded_once:
            self.refresh_all_data()
            self.loaded_once = True

    def show_pembelian_baru(self):
        if not self.top_actions.winfo_ismapped():
            self.top_actions.pack(fill="x", before=self.content)
        self.page_baru.tkraise()

    def show_invoice(self):
        if self.top_actions.winfo_ismapped():
            self.top_actions.pack_forget()
        self.page_invoice.tkraise()
        if not self.invoice_rows:
            self.load_invoices()

    def refresh_all_data(self):
        def worker():
            try:
                self.suppliers = self.fetch_suppliers("")
            except Exception:
                self.suppliers = []
            try:
                self.products = self.fetch_products("")
            except Exception:
                self.products = []
            try:
                self.load_invoices(async_call=False)
            except Exception:
                pass

        threading.Thread(target=worker, daemon=True).start()

    def fetch_suppliers(self, query):
        params = {"q": query.strip()} if query else None
        try:
            payload = self._request_json("GET", "suplier/search", params=params)
        except Exception:
            payload = self._request_json("GET", "suplier", params=params)

        rows = []
        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            if isinstance(payload.get("data"), list):
                rows = payload.get("data")
            elif isinstance(payload.get("suplier"), list):
                rows = payload.get("suplier")
            elif isinstance(payload.get("items"), list):
                rows = payload.get("items")

        result = []
        for r in rows:
            if not isinstance(r, dict):
                continue
            result.append(
                {
                    "id": r.get("suplier_id") or r.get("id") or 0,
                    "nama": r.get("suplier_nama") or r.get("nama") or "",
                    "raw": r,
                }
            )
        return result

    def fetch_products(self, query):
        params = {"page": 1, "limit": 200, "currentPage": 1, "pageSize": 200, "perPage": 200}
        if query:
            params["q"] = query.strip()

        payload = None
        if query:
            try:
                payload = self._request_json("GET", "produk/search", params=params)
            except Exception:
                payload = None
        if payload is None:
            try:
                payload = self._request_json("GET", "produk", params=params)
            except Exception:
                payload = self._request_json("GET", "produk/semua")

        rows = []
        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            if isinstance(payload.get("data"), list):
                rows = payload.get("data")
            elif isinstance(payload.get("produk"), list):
                rows = payload.get("produk")
            elif isinstance(payload.get("items"), list):
                rows = payload.get("items")

        result = []
        q = query.lower().strip() if query else ""
        for r in rows:
            if not isinstance(r, dict):
                continue
            obj = {
                "id": r.get("produk_id") or r.get("id") or 0,
                "kode": r.get("produk_kode") or r.get("kode") or "",
                "nama": r.get("produk_nama") or r.get("nama") or "",
                "satuan": r.get("produk_satuan") or r.get("satuan") or "",
                "harga": r.get("produk_hna") if r.get("produk_hna") is not None else (r.get("produk_harga_modal") if r.get("produk_harga_modal") is not None else r.get("harga", 0)),
                "raw": r,
            }
            if q and q not in f"{obj['kode']} {obj['nama']}".lower():
                continue
            result.append(obj)
        return result

    def open_supplier_modal(self):
        win = tk.Toplevel(self.parent)
        win.title("Pilih Suplier")
        self._set_window_icon(win)
        win.geometry("720x440")
        win.transient(self.parent)
        win.grab_set()

        top = ttk.Frame(win)
        top.pack(fill="x", padx=4, pady=4)
        sv = tk.StringVar()
        entry = ttk.Entry(top, textvariable=sv)
        entry.pack(side="left", fill="x", expand=True)

        table_wrap = ttk.Frame(win)
        table_wrap.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        table = ttk.Treeview(table_wrap, columns=("id", "nama"), show="headings")
        table.heading("id", text="ID")
        table.heading("nama", text="Nama Suplier")
        table.column("id", width=100, anchor="w")
        table.column("nama", width=560, anchor="w")
        table.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        row_map = {}

        def reload_rows(*_args):
            q = sv.get().strip()
            try:
                rows = self.fetch_suppliers(q)
            except Exception as e:
                messagebox.showerror("Error", f"Gagal memuat suplier:\n{e}", parent=win)
                return
            for iid in table.get_children():
                table.delete(iid)
            row_map.clear()
            for r in rows:
                iid = table.insert("", "end", values=(r["id"], r["nama"]))
                row_map[iid] = r

        def pilih():
            sel = table.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih suplier terlebih dahulu.", parent=win)
                return
            selected = row_map.get(sel[0])
            if not selected:
                return
            self.selected_supplier = selected
            self.supplier_var.set(selected["nama"])
            win.destroy()

        ttk.Button(top, text="Cari", command=reload_rows).pack(side="left", padx=2)
        ttk.Button(top, text="Pilih", command=pilih).pack(side="left", padx=2)
        table.bind("<Double-1>", lambda _e: pilih())

        def on_key(_e):
            if hasattr(win, "_after_id") and win._after_id:
                win.after_cancel(win._after_id)
            win._after_id = win.after(250, reload_rows)

        entry.bind("<KeyRelease>", on_key)
        reload_rows()

    def open_product_modal(self):
        win = tk.Toplevel(self.parent)
        win.title("Pilih Barang")
        self._set_window_icon(win)
        win.geometry("960x520")
        win.transient(self.parent)
        win.grab_set()

        top = ttk.Frame(win)
        top.pack(fill="x", padx=4, pady=4)
        sv = tk.StringVar()
        entry = ttk.Entry(top, textvariable=sv)
        entry.pack(side="left", fill="x", expand=True)

        table_wrap = ttk.Frame(win)
        table_wrap.pack(fill="both", expand=True, padx=4, pady=(0, 4))

        cols = ("id", "kode", "nama", "satuan", "harga")
        table = ttk.Treeview(table_wrap, columns=cols, show="headings")
        table.heading("id", text="ID")
        table.heading("kode", text="Kode")
        table.heading("nama", text="Nama Barang")
        table.heading("satuan", text="Satuan")
        table.heading("harga", text="Harga")
        table.column("id", width=80, anchor="w")
        table.column("kode", width=150, anchor="w")
        table.column("nama", width=440, anchor="w")
        table.column("satuan", width=90, anchor="w")
        table.column("harga", width=140, anchor="w")
        table.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        row_map = {}

        def reload_rows(*_args):
            q = sv.get().strip()
            try:
                rows = self.fetch_products(q)
            except Exception as e:
                messagebox.showerror("Error", f"Gagal memuat produk:\n{e}", parent=win)
                return
            for iid in table.get_children():
                table.delete(iid)
            row_map.clear()
            for r in rows:
                iid = table.insert(
                    "",
                    "end",
                    values=(r["id"], r["kode"], r["nama"], r["satuan"], self._format_rupiah(r["harga"])),
                )
                row_map[iid] = r

        def pilih():
            sel = table.selection()
            if not sel:
                messagebox.showwarning("Peringatan", "Pilih barang terlebih dahulu.", parent=win)
                return
            selected = row_map.get(sel[0])
            if not selected:
                return
            self._add_or_update_item(selected)
            win.destroy()

        ttk.Button(top, text="Cari", command=reload_rows).pack(side="left", padx=2)
        ttk.Button(top, text="Pilih", command=pilih).pack(side="left", padx=2)
        table.bind("<Double-1>", lambda _e: pilih())

        def on_key(_e):
            if hasattr(win, "_after_id") and win._after_id:
                win.after_cancel(win._after_id)
            win._after_id = win.after(250, reload_rows)

        entry.bind("<KeyRelease>", on_key)
        reload_rows()

    def _add_or_update_item(self, product):
        pid = self._to_int(product.get("id"))
        for item in self.items:
            if self._to_int(item.get("produk_id")) == pid:
                item["jumlah"] = self._to_int(item.get("jumlah")) + 1
                self.render_item_table()
                self.recalculate_totals()
                return

        self.items.append(
            {
                "produk_id": pid,
                "nama": product.get("nama", ""),
                "harga": self._to_float(product.get("harga", 0)),
                "jumlah": 1,
                "diskon": 0,
                "expired": "",
            }
        )
        self.render_item_table()
        self.recalculate_totals()

    def remove_selected_item(self):
        sel = self.item_table.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih item yang ingin dihapus.")
            return
        iid = sel[0]
        try:
            idx = int(iid)
        except Exception:
            return
        if 0 <= idx < len(self.items):
            del self.items[idx]
        self.render_item_table()
        self.recalculate_totals()

    def render_item_table(self):
        for iid in self.item_table.get_children():
            self.item_table.delete(iid)

        for idx, item in enumerate(self.items):
            line_total = self._calc_item_total(item)
            self.item_table.insert(
                "",
                "end",
                iid=str(idx),
                values=(
                    item.get("produk_id", ""),
                    item.get("nama", ""),
                    self._format_rupiah(item.get("harga", 0)),
                    item.get("jumlah", 0),
                    item.get("diskon", 0),
                    self._format_rupiah(line_total),
                    item.get("expired", ""),
                    "Hapus",
                ),
            )

    def _on_item_single_click(self, event):
        region = self.item_table.identify("region", event.x, event.y)
        if region != "cell":
            return
        row_id = self.item_table.identify_row(event.y)
        col_id = self.item_table.identify_column(event.x)
        if not row_id or not col_id:
            return
        col_index = int(col_id.replace("#", "")) - 1
        if col_index != 7:
            return
        try:
            idx = int(row_id)
        except Exception:
            return
        if idx < 0 or idx >= len(self.items):
            return
        del self.items[idx]
        self.render_item_table()
        self.recalculate_totals()

    def _on_item_double_click(self, event):
        region = self.item_table.identify("region", event.x, event.y)
        if region != "cell":
            return

        row_id = self.item_table.identify_row(event.y)
        col_id = self.item_table.identify_column(event.x)
        if not row_id or not col_id:
            return

        col_index = int(col_id.replace("#", "")) - 1
        editable = {2: "harga", 3: "jumlah", 4: "diskon", 6: "expired"}
        key = editable.get(col_index)
        if not key:
            return

        bbox = self.item_table.bbox(row_id, col_id)
        if not bbox:
            return

        x, y, w, h = bbox
        try:
            idx = int(row_id)
        except Exception:
            return
        if idx < 0 or idx >= len(self.items):
            return

        old_val = self.items[idx].get(key, "")
        if key == "harga":
            old_val = str(self._to_int(old_val))

        editor = ttk.Entry(self.item_table)
        editor.insert(0, str(old_val))
        editor.place(x=x, y=y, width=w, height=h)
        editor.focus_set()

        def save_edit(_event=None):
            value = editor.get().strip()
            if key == "harga":
                self.items[idx][key] = self._to_float(value)
            elif key == "jumlah":
                qty = max(1, self._to_int(value))
                self.items[idx][key] = qty
            elif key == "diskon":
                disc = self._to_float(value)
                if disc < 0:
                    disc = 0
                if disc > 100:
                    disc = 100
                self.items[idx][key] = disc
            else:
                self.items[idx][key] = value
            editor.destroy()
            self.render_item_table()
            self.recalculate_totals()

        editor.bind("<Return>", save_edit)
        editor.bind("<FocusOut>", save_edit)
        editor.bind("<Escape>", lambda _e: editor.destroy())

    def _on_invoice_calc_input(self, _event=None):
        self.recalculate_totals()

    def _calc_item_total(self, item):
        harga = self._to_float(item.get("harga", 0))
        jumlah = max(1, self._to_int(item.get("jumlah", 1)))
        diskon = self._to_float(item.get("diskon", 0))
        if diskon < 0:
            diskon = 0
        if diskon > 100:
            diskon = 100
        gross = harga * jumlah
        cut = gross * (diskon / 100.0)
        return max(0.0, gross - cut)

    def recalculate_totals(self):
        sub_total = 0.0
        for item in self.items:
            sub_total += self._calc_item_total(item)

        invoice_discount_pct = self._to_float(self.diskon_var.get())
        if invoice_discount_pct < 0:
            invoice_discount_pct = 0
        if invoice_discount_pct > 100:
            invoice_discount_pct = 100

        ppn_pct = self._to_float(self.ppn_var.get())
        if ppn_pct < 0:
            ppn_pct = 0
        if ppn_pct > 100:
            ppn_pct = 100

        invoice_discount_nominal = sub_total * (invoice_discount_pct / 100.0)
        dpp = max(0.0, sub_total - invoice_discount_nominal)
        ppn_nominal = dpp * (ppn_pct / 100.0)
        total = dpp + ppn_nominal

        self.sub_total_var.set(self._format_rupiah(sub_total))
        self.diskon_nominal_var.set(self._format_rupiah(invoice_discount_nominal))
        self.ppn_nominal_var.set(self._format_rupiah(ppn_nominal))
        self.total_var.set(self._format_rupiah(total))

        return {
            "sub_total": self._to_int(sub_total),
            "diskon_nominal": self._to_int(invoice_discount_nominal),
            "ppn_nominal": self._to_int(ppn_nominal),
            "total": self._to_int(total),
            "diskon_pct": invoice_discount_pct,
            "ppn_pct": ppn_pct,
        }

    def _build_payload(self):
        calc = self.recalculate_totals()

        transaksi_produk = []
        transaksi_harga = []
        transaksi_jumlah = []
        transaksi_diskon = []
        transaksi_total = []
        transaksi_expired = []

        for item in self.items:
            transaksi_produk.append(self._to_int(item.get("produk_id")))
            transaksi_harga.append(self._to_int(item.get("harga", 0)))
            transaksi_jumlah.append(max(1, self._to_int(item.get("jumlah", 1))))
            transaksi_diskon.append(self._to_float(item.get("diskon", 0)))
            transaksi_total.append(self._to_int(self._calc_item_total(item)))
            transaksi_expired.append(item.get("expired") or "")

        return {
            "nomor": self.nomor_var.get().strip(),
            "tanggal": self.tanggal_var.get().strip(),
            "suplier_id": self._to_int(self.selected_supplier.get("id") if self.selected_supplier else 0),
            "gudang_id": self._to_int(self.gudang_var.get()) or self._to_int(self.user_id),
            "sub_total": calc["sub_total"],
            "diskon": self._to_float(self.diskon_var.get()),
            "ppn": self._to_float(self.ppn_var.get()),
            "total": calc["total"],
            "transaksi_produk": transaksi_produk,
            "transaksi_harga": transaksi_harga,
            "transaksi_jumlah": transaksi_jumlah,
            "transaksi_diskon": transaksi_diskon,
            "transaksi_total": transaksi_total,
            "transaksi_expired": transaksi_expired,
        }

    def _validate_form(self):
        if not self.nomor_var.get().strip():
            return "Nomor invoice wajib diisi."
        if not self.tanggal_var.get().strip():
            return "Tanggal wajib diisi."
        if not self.selected_supplier:
            return "Suplier wajib dipilih."
        if not self.items:
            return "Barang pembelian belum ada."
        return None

    def create_pembelian(self):
        err = self._validate_form()
        if err:
            messagebox.showwarning("Validasi", err)
            return
        if self.is_saving:
            messagebox.showinfo("Info", "Penyimpanan masih diproses, mohon tunggu.")
            return

        self.is_saving = True
        self.btn_simpan.configure(state="disabled")

        def worker():
            try:
                payload = self._build_payload()
                res = self._request_json("POST", "pembelian", payload=payload)
                msg = "Data pembelian berhasil disimpan."
                if isinstance(res, dict) and res.get("message"):
                    msg = str(res.get("message"))
                self.parent.after(0, lambda: self._after_save_success(msg))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", f"Gagal menyimpan pembelian:\n{e}"))
            finally:
                self.parent.after(0, self._unlock_save)

        threading.Thread(target=worker, daemon=True).start()

    def update_pembelian(self):
        if not self.selected_invoice_id:
            messagebox.showwarning("Peringatan", "Pilih invoice dari halaman Invoice Pembelian untuk edit.")
            return

        err = self._validate_form()
        if err:
            messagebox.showwarning("Validasi", err)
            return
        if self.is_saving:
            messagebox.showinfo("Info", "Penyimpanan masih diproses, mohon tunggu.")
            return

        self.is_saving = True
        self.btn_simpan.configure(state="disabled")

        def worker():
            try:
                payload = self._build_payload()
                res = self._request_json("PUT", f"pembelian/{self.selected_invoice_id}", payload=payload)
                msg = "Data pembelian berhasil diperbarui."
                if isinstance(res, dict) and res.get("message"):
                    msg = str(res.get("message"))
                self.parent.after(0, lambda: self._after_save_success(msg))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", f"Gagal update pembelian:\n{e}"))
            finally:
                self.parent.after(0, self._unlock_save)

        threading.Thread(target=worker, daemon=True).start()

    def _unlock_save(self):
        self.is_saving = False
        self.btn_simpan.configure(state="normal")

    def _after_save_success(self, message):
        messagebox.showinfo("Sukses", message)
        self.reset_form()
        self.load_invoices()

    def reset_form(self):
        self.selected_invoice_id = None
        self.selected_supplier = None
        self.items = []

        self.nomor_var.set(self._generate_nomor())
        self.tanggal_var.set(datetime.now().strftime("%Y-%m-%d"))
        self.supplier_var.set("")
        self.gudang_var.set(str(self.user_id))
        self.diskon_var.set("0")
        self.ppn_var.set("11")

        self.render_item_table()
        self.recalculate_totals()
        self.show_pembelian_baru()

    def _generate_nomor(self):
        return f"INV-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    def _parse_invoice_list(self, payload):
        rows = []
        total_pages = None
        current_page = self.invoice_page

        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            if isinstance(payload.get("data"), list):
                rows = payload.get("data")
            elif isinstance(payload.get("items"), list):
                rows = payload.get("items")
            elif isinstance(payload.get("rows"), list):
                rows = payload.get("rows")

            meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}
            total_pages = meta.get("totalPages") or payload.get("total_pages") or payload.get("last_page")
            current_page = meta.get("currentPage") or payload.get("current_page") or payload.get("page") or self.invoice_page

            if total_pages is None:
                total_items = meta.get("totalItems") or payload.get("total")
                if isinstance(total_items, int) and total_items > 0:
                    total_pages = max(1, (total_items + self.invoice_page_size - 1) // self.invoice_page_size)

        if not isinstance(rows, list):
            rows = []

        if total_pages is None:
            total_pages = max(1, (len(rows) + self.invoice_page_size - 1) // self.invoice_page_size) if rows else 1
            start = (self.invoice_page - 1) * self.invoice_page_size
            end = start + self.invoice_page_size
            rows = rows[start:end]

        normalized = []
        for r in rows:
            if not isinstance(r, dict):
                continue
            normalized.append(
                {
                    "id": r.get("invoice_beli_id") or r.get("id") or 0,
                    "nomor": r.get("invoice_beli_nomor") or r.get("nomor") or "",
                    "tanggal": (r.get("invoice_beli_tanggal") or r.get("tanggal") or "")[:10],
                    "suplier": r.get("suplier_nama") or r.get("supplier_nama") or "",
                    "suplier_id": r.get("invoice_beli_suplier") or r.get("suplier_id") or r.get("supplier_id") or 0,
                    "gudang_id": r.get("invoice_beli_gudang") or r.get("gudang_id") or 0,
                    "sub_total": r.get("invoice_beli_sub_total") or r.get("sub_total") or 0,
                    "diskon": r.get("invoice_beli_diskon") if r.get("invoice_beli_diskon") is not None else r.get("diskon", 0),
                    "ppn": r.get("invoice_beli_ppn") if r.get("invoice_beli_ppn") is not None else r.get("ppn", 0),
                    "total": r.get("invoice_beli_total") or r.get("total") or 0,
                    "raw": r,
                }
            )

        return normalized, max(1, self._to_int(total_pages)), max(1, self._to_int(current_page))

    def load_invoices(self, async_call=True):
        def worker():
            try:
                params = {
                    "page": self.invoice_page,
                    "limit": self.invoice_page_size,
                    "currentPage": self.invoice_page,
                    "pageSize": self.invoice_page_size,
                    "perPage": self.invoice_page_size,
                }
                payload = self._request_json("GET", "pembelian", params=params)
                rows, pages, current = self._parse_invoice_list(payload)
                self.parent.after(0, lambda: self._render_invoice_table(rows, pages, current))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", f"Gagal memuat invoice:\n{e}"))

        if async_call:
            threading.Thread(target=worker, daemon=True).start()
        else:
            worker()

    def _render_invoice_table(self, rows, pages, current):
        self.invoice_rows = rows
        self.invoice_pages = max(1, pages)
        self.invoice_page = max(1, min(current, self.invoice_pages))
        self.invoice_page_var.set(f"Page {self.invoice_page} / {self.invoice_pages}")
        self.apply_invoice_filter()

    def apply_invoice_filter(self):
        q = self.invoice_search_var.get().strip().lower()
        if q:
            self.invoice_filtered = [
                r for r in self.invoice_rows if q in f"{r.get('nomor','')} {r.get('suplier','')} {r.get('tanggal','')}".lower()
            ]
        else:
            self.invoice_filtered = list(self.invoice_rows)

        for iid in self.invoice_table.get_children():
            self.invoice_table.delete(iid)

        for row in self.invoice_filtered:
            self.invoice_table.insert(
                "",
                "end",
                iid=str(row.get("id")),
                values=(
                    row.get("id", ""),
                    row.get("nomor", ""),
                    row.get("tanggal", ""),
                    row.get("suplier", ""),
                    self._format_rupiah(row.get("sub_total", 0)),
                    f"{self._to_float(row.get('diskon', 0)):.2f}%",
                    f"{self._to_float(row.get('ppn', 0)):.2f}%",
                    self._format_rupiah(row.get("total", 0)),
                ),
            )

    def _on_invoice_filter_realtime(self, _event):
        if self._invoice_filter_after is not None:
            self.parent.after_cancel(self._invoice_filter_after)
        self._invoice_filter_after = self.parent.after(250, self.apply_invoice_filter)

    def invoice_prev_page(self):
        if self.invoice_page > 1:
            self.invoice_page -= 1
            self.load_invoices()

    def invoice_next_page(self):
        if self.invoice_page < self.invoice_pages:
            self.invoice_page += 1
            self.load_invoices()

    def _on_invoice_right_click(self, event):
        row_id = self.invoice_table.identify_row(event.y)
        if row_id:
            self.invoice_table.selection_set(row_id)
            self.invoice_menu.post(event.x_root, event.y_root)

    def _get_selected_invoice(self):
        sel = self.invoice_table.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih invoice terlebih dahulu.")
            return None
        sid = sel[0]
        for row in self.invoice_filtered:
            if str(row.get("id")) == str(sid):
                return row
        return None

    def edit_selected_invoice(self):
        selected = self._get_selected_invoice()
        if not selected:
            return

        invoice_id = selected.get("id")
        if not invoice_id:
            messagebox.showwarning("Peringatan", "ID invoice tidak valid.")
            return

        def worker():
            try:
                detail = self._request_json("GET", f"pembelian/{invoice_id}")
                self.parent.after(0, lambda: self._load_invoice_to_form(selected, detail))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", f"Gagal memuat detail invoice:\n{e}"))

        threading.Thread(target=worker, daemon=True).start()

    def _load_invoice_to_form(self, basic_row, detail_payload):
        data = detail_payload if isinstance(detail_payload, dict) else {}
        if isinstance(data.get("data"), dict):
            data = data.get("data")

        self.selected_invoice_id = self._to_int(basic_row.get("id"))
        self.nomor_var.set(basic_row.get("nomor", ""))
        self.tanggal_var.set(basic_row.get("tanggal", datetime.now().strftime("%Y-%m-%d")))
        self.diskon_var.set(str(self._to_float(basic_row.get("diskon", 0))))
        self.ppn_var.set(str(self._to_float(basic_row.get("ppn", 11))))
        detail_gudang_id = self._to_int(
            data.get("invoice_beli_gudang") or data.get("gudang_id") or 0
        )
        list_gudang_id = self._to_int(basic_row.get("gudang_id"))
        final_gudang_id = detail_gudang_id or list_gudang_id or self._to_int(self.user_id)
        self.gudang_var.set(str(final_gudang_id))

        sup_id = self._to_int(basic_row.get("suplier_id"))
        sup_name = basic_row.get("suplier", "")
        self.selected_supplier = {"id": sup_id, "nama": sup_name}
        self.supplier_var.set(sup_name)

        transaksi = data.get("transaksi") if isinstance(data.get("transaksi"), list) else []
        items = []
        for tr in transaksi:
            if not isinstance(tr, dict):
                continue
            items.append(
                {
                    "produk_id": tr.get("transaksi_beli_produk") or tr.get("produk_id") or 0,
                    "nama": tr.get("produk_nama") or tr.get("nama") or "",
                    "harga": tr.get("transaksi_beli_harga") or tr.get("harga") or 0,
                    "jumlah": tr.get("transaksi_beli_jumlah") or tr.get("jumlah") or 1,
                    "diskon": tr.get("transaksi_beli_diskon") if tr.get("transaksi_beli_diskon") is not None else tr.get("diskon", 0),
                    "expired": (tr.get("transaksi_beli_expired") or tr.get("expired") or "")[:10],
                }
            )

        self.items = items
        self.render_item_table()
        self.recalculate_totals()
        self.show_pembelian_baru()

    def delete_selected_invoice(self):
        selected = self._get_selected_invoice()
        if not selected:
            return

        inv_id = selected.get("id")
        if not inv_id:
            messagebox.showwarning("Peringatan", "ID invoice tidak valid.")
            return

        if not messagebox.askyesno("Konfirmasi", f"Hapus invoice {selected.get('nomor','')}?"):
            return

        def worker():
            try:
                res = self._request_json("DELETE", f"pembelian/{inv_id}")
                msg = "Invoice berhasil dihapus."
                if isinstance(res, dict) and res.get("message"):
                    msg = str(res.get("message"))
                self.parent.after(0, lambda: messagebox.showinfo("Sukses", msg))
                self.parent.after(0, self.load_invoices)
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", f"Gagal menghapus invoice:\n{e}"))

        threading.Thread(target=worker, daemon=True).start()

