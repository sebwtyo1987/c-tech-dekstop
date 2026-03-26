import json
import threading
import urllib.request
import urllib.error
from urllib.parse import urlencode, urljoin
import tkinter as tk
from tkinter import ttk, messagebox


class BarangPage:
    def __init__(self, parent, api_base_url, base_dir):
        self.parent = parent
        self.api_base_url = api_base_url
        self.base_dir = base_dir
        self.token = self._load_token()

        self.barang_page = 1
        self.barang_page_size = 30
        self.barang_total_pages = 1
        self.loaded_once = False
        self.search_query = ""
        self.current_rows = []
        self.current_row_map = {}
        self._search_after_id = None

        self._build_ui()

    def _set_window_icon(self, window):
        icon_path = f"{self.base_dir}\\gambar\\logo.ico"
        try:
            if icon_path and window and window.winfo_exists():
                window.iconbitmap(icon_path)
        except Exception:
            pass

    def _format_rupiah(self, value):
        try:
            number = int(round(float(value)))
        except (TypeError, ValueError):
            number = 0
        return f"Rp {number:,}".replace(",", ".")

    def _build_ui(self):
        self.main = ttk.Frame(self.parent, style="Content.TFrame")
        self.main.pack(fill="both", expand=True)

        style = ttk.Style()
        style.configure("BarangAction.TButton", font=("Segoe UI", 9, "bold"), padding=(6, 1))
        style.configure("BarangPager.TButton", font=("Segoe UI", 9, "bold"), padding=(8, 2))

        top = ttk.Frame(self.main, style="Topbar.TFrame", height=30)
        top.pack(side="top", fill="x")
        top.pack_propagate(False)

        ttk.Button(top, text="Master Barang", style="TopMenu.TButton", command=lambda: self.load_page(1)).pack(
            side="left", padx=(2, 1), pady=2
        ) 

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(2, 1), pady=2)
        search_entry.bind("<Return>", lambda _e: self.search())
        search_entry.bind("<KeyRelease>", self._on_search_realtime)

        ttk.Button(top, text="Cari", style="BarangAction.TButton", command=self.search).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Reset", style="BarangAction.TButton", command=self.reset_search).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Tambah", style="BarangAction.TButton", command=self.open_create_dialog).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Edit", style="BarangAction.TButton", command=self.open_edit_dialog).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Hapus", style="BarangAction.TButton", command=self.delete_selected).pack(side="left", padx=1, pady=2)
        ttk.Button(
            top,
            text="Refresh",
            style="BarangAction.TButton",
            command=lambda: self.load_page(self.barang_page),
        ).pack(side="left", padx=1, pady=2)

        table_wrap = ttk.Frame(self.main, style="Content.TFrame")
        table_wrap.pack(side="top", fill="both", expand=True)

        columns = ("id", "kode", "nama", "stok", "harga", "kategori")
        self.table = ttk.Treeview(table_wrap, columns=columns, show="headings")
        self.table.heading("id", text="ID")
        self.table.heading("kode", text="Kode")
        self.table.heading("nama", text="Nama Barang")
        self.table.heading("stok", text="Stok")
        self.table.heading("harga", text="Harga Jual")
        self.table.heading("kategori", text="Kategori")
        self.table.column("id", width=70, anchor="w")
        self.table.column("kode", width=160, anchor="w")
        self.table.column("nama", width=520, anchor="w")
        self.table.column("stok", width=80, anchor="w")
        self.table.column("harga", width=150, anchor="w")
        self.table.column("kategori", width=200, anchor="w")
        self.table.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(table_wrap, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        pager = ttk.Frame(self.main, style="Content.TFrame", height=34)
        pager.pack(side="bottom", fill="x")
        pager.pack_propagate(False)

        ttk.Button(pager, text="Sebelumnya", style="BarangPager.TButton", command=self.go_prev).pack(
            side="left", padx=2, pady=3
        )
        ttk.Button(pager, text="Sesudahnya", style="BarangPager.TButton", command=self.go_next).pack(
            side="right", padx=2, pady=3
        )
        self.page_var = tk.StringVar(value="Page 1 / 1")
        ttk.Label(pager, textvariable=self.page_var).pack(side="left", padx=8, pady=3)

    def on_show(self):
        if not self.loaded_once:
            self.load_page(1)

    def _load_token(self):
        user_path = f"{self.base_dir}\\user.json"
        try:
            with open(user_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            token = data.get("token")
            return token if isinstance(token, str) and token.strip() else None
        except Exception:
            return None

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
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return json.loads(raw) if raw else {}

    def search(self):
        self.search_query = self.search_var.get().strip()
        self.load_page(1)

    def reset_search(self):
        self.search_var.set("")
        self.search_query = ""
        self.load_page(1)

    def _on_search_realtime(self, _event):
        if self._search_after_id is not None:
            self.parent.after_cancel(self._search_after_id)
        self._search_after_id = self.parent.after(300, self.search)

    def go_prev(self):
        if self.barang_page > 1:
            self.load_page(self.barang_page - 1)

    def go_next(self):
        if self.barang_page < self.barang_total_pages:
            self.load_page(self.barang_page + 1)

    def load_page(self, page):
        self.barang_page = max(1, int(page))

        def worker():
            try:
                rows, total_pages, current_page = self.fetch_rows(self.barang_page, self.barang_page_size, self.search_query)
                self.parent.after(0, lambda: self.render_rows(rows, total_pages, current_page))
            except Exception as e:
                self.parent.after(0, lambda err=str(e): self.set_error(err))

        threading.Thread(target=worker, daemon=True).start()

    def set_error(self, text):
        messagebox.showerror("Error", f"Gagal memuat data barang:\n{text}")

    def fetch_rows(self, page, limit, query):
        params = {
            "page": page,
            "limit": limit,
            "currentPage": page,
            "pageSize": limit,
            "perPage": limit,
        }

        if query:
            payload = self._request_json("GET", "produk/search", params={"q": query, **params})
            return self.parse_payload(payload, page, limit, prefer_slice=True)

        try:
            payload = self._request_json("GET", "produk", params=params)
            return self.parse_payload(payload, page, limit, prefer_slice=False)
        except Exception:
            payload = self._request_json("GET", "produk/semua")
            return self.parse_payload(payload, page, limit, prefer_slice=True)

    def fetch_categories(self):
        try:
            payload = self._request_json("GET", "kategori")
        except Exception:
            payload = self._request_json("GET", "kategori/search", params={"q": ""})

        items = []
        if isinstance(payload, list):
            items = payload
        elif isinstance(payload, dict):
            if isinstance(payload.get("data"), list):
                items = payload.get("data")
            elif isinstance(payload.get("items"), list):
                items = payload.get("items")
            elif isinstance(payload.get("results"), list):
                items = payload.get("results")
            elif isinstance(payload.get("rows"), list):
                items = payload.get("rows")
            elif isinstance(payload.get("kategori"), list):
                items = payload.get("kategori")

        categories = []
        for item in items:
            if not isinstance(item, dict):
                continue
            cat_id = item.get("kategori_id") if item.get("kategori_id") is not None else item.get("id")
            cat_name = (
                item.get("kategori_nama")
                or item.get("nama_kategori")
                or item.get("nama")
                or item.get("kategori")
                or ""
            )
            try:
                cat_id = int(cat_id)
            except (TypeError, ValueError):
                continue
            categories.append({"id": cat_id, "nama": str(cat_name).strip() or f"Kategori {cat_id}"})
        return categories

    def parse_payload(self, payload, page, limit, prefer_slice):
        items = []
        total_pages = None
        current_page = page

        if isinstance(payload, list):
            items = payload
        elif isinstance(payload, dict):
            meta = payload.get("meta") if isinstance(payload.get("meta"), dict) else {}

            if isinstance(payload.get("data"), list):
                items = payload.get("data")
            elif isinstance(payload.get("items"), list):
                items = payload.get("items")
            elif isinstance(payload.get("results"), list):
                items = payload.get("results")
            elif isinstance(payload.get("rows"), list):
                items = payload.get("rows")
            elif isinstance(payload.get("produk"), list):
                items = payload.get("produk")

            total_pages = (
                meta.get("totalPages")
                or payload.get("total_pages")
                or payload.get("last_page")
                or payload.get("pages")
            )
            current_page = (
                meta.get("currentPage")
                or payload.get("current_page")
                or payload.get("page")
                or page
            )

            if total_pages is None:
                total_items = meta.get("totalItems") or payload.get("total") or payload.get("count")
                if isinstance(total_items, int) and total_items > 0:
                    total_pages = max(1, (total_items + limit - 1) // limit)

        if not isinstance(items, list):
            items = []

        if total_pages is None:
            total_pages = max(1, (len(items) + limit - 1) // limit) if items else 1
            prefer_slice = True
        else:
            total_pages = max(1, int(total_pages))

        if prefer_slice:
            start = (page - 1) * limit
            end = start + limit
            items = items[start:end]

        rows = []
        for item in items:
            if not isinstance(item, dict):
                continue
            rows.append(
                {
                    "id": item.get("produk_id") or item.get("id") or "",
                    "kode": item.get("produk_kode") or item.get("kode_produk") or item.get("kode") or "",
                    "nama": item.get("produk_nama") or item.get("nama_produk") or item.get("nama") or "",
                    "stok": item.get("produk_stok") if item.get("produk_stok") is not None else item.get("stok", ""),
                    "harga": item.get("produk_harga_jual") if item.get("produk_harga_jual") is not None else item.get("harga_jual", ""),
                    "kategori": item.get("kategori") or item.get("produk_kategori") or "",
                    "_raw": item,
                }
            )

        return rows, total_pages, current_page

    def render_rows(self, rows, total_pages, current_page):
        self.loaded_once = True
        self.barang_total_pages = max(1, int(total_pages))
        cp = max(1, min(int(current_page), self.barang_total_pages))
        req = max(1, min(int(self.barang_page), self.barang_total_pages))
        self.barang_page = req if cp == 1 and req > 1 else cp
        self.page_var.set(f"Page {self.barang_page} / {self.barang_total_pages}")

        self.current_rows = rows
        self.current_row_map = {}
        for item_id in self.table.get_children():
            self.table.delete(item_id)
        for row in rows:
            iid = self.table.insert(
                "",
                "end",
                values=(
                    row["id"],
                    row["kode"],
                    row["nama"],
                    row["stok"],
                    self._format_rupiah(row["harga"]),
                    row["kategori"],
                ),
            )
            self.current_row_map[iid] = row

    def _get_selected(self):
        sel = self.table.selection()
        if not sel:
            messagebox.showwarning("Peringatan", "Pilih data barang terlebih dahulu.")
            return None
        return self.current_row_map.get(sel[0])

    def open_create_dialog(self):
        self._open_form_dialog(mode="create")

    def open_edit_dialog(self):
        selected = self._get_selected()
        if not selected:
            return
        self._open_form_dialog(mode="edit", row=selected)

    def _open_form_dialog(self, mode, row=None):
        win = tk.Toplevel(self.parent)
        win.title("Tambah Barang" if mode == "create" else "Edit Barang")
        self._set_window_icon(win)
        root = self.parent.winfo_toplevel()
        root.update_idletasks()
        root_w = root.winfo_width() or 1200
        root_h = root.winfo_height() or 700
        width = max(980, int(root_w * 0.9))
        height = max(520, int(root_h * 0.85))
        x = root.winfo_x() + max(0, (root_w - width) // 2)
        y = root.winfo_y() + max(0, (root_h - height) // 2)
        win.geometry(f"{width}x{height}+{x}+{y}")
        win.minsize(900, 500)
        win.transient(root)
        win.grab_set()

        try:
            categories = self.fetch_categories()
        except Exception as e:
            win.destroy()
            messagebox.showerror("Error", f"Gagal memuat kategori dari API:\n{e}")
            return

        if not categories:
            win.destroy()
            messagebox.showerror("Error", "Data kategori kosong. Tambahkan kategori terlebih dahulu di server.")
            return

        form = ttk.Frame(win, padding=6)
        form.pack(fill="both", expand=True)

        selected_kategori = row.get("_raw", {}).get("produk_kategori", 0) if row else 0
        try:
            selected_kategori = int(selected_kategori)
        except (TypeError, ValueError):
            selected_kategori = 0

        category_map = {}
        category_values = []
        for c in categories:
            label = f"{c['nama']} (ID: {c['id']})"
            category_values.append(label)
            category_map[label] = c["id"]

        category_label_var = tk.StringVar()

        vars_map = {
            "nama": tk.StringVar(value=row["nama"] if row else ""),
            "satuan": tk.StringVar(value=row.get("_raw", {}).get("produk_satuan", "pcs") if row else "pcs"),
            "kategori": tk.StringVar(value=""),
            "stok": tk.StringVar(value=str(row["stok"]) if row else "0"),
            "harga": tk.StringVar(value=str(row["harga"]) if row else "0"),
        }

        labels = [
            ("Nama", "nama"),
            ("Satuan", "satuan"),
            ("Kategori", "kategori"),
            ("Stok", "stok"),
            ("Harga Jual", "harga"),
        ]
        for idx, (label, key) in enumerate(labels):
            ttk.Label(form, text=label).grid(row=idx, column=0, sticky="w", padx=2, pady=2)
            if key == "kategori":
                category_box = ttk.Combobox(
                    form,
                    textvariable=category_label_var,
                    values=category_values,
                    state="readonly",
                )
                category_box.grid(row=idx, column=1, sticky="ew", padx=2, pady=2)
                preselected_label = None
                for label_value, label_id in category_map.items():
                    if label_id == selected_kategori:
                        preselected_label = label_value
                        break
                if not preselected_label and category_values:
                    preselected_label = category_values[0]
                if preselected_label:
                    category_label_var.set(preselected_label)
                    vars_map["kategori"].set(str(category_map.get(preselected_label, 0)))

                def on_category_change(_event):
                    picked = category_label_var.get()
                    vars_map["kategori"].set(str(category_map.get(picked, 0)))

                category_box.bind("<<ComboboxSelected>>", on_category_change)
            else:
                ttk.Entry(form, textvariable=vars_map[key]).grid(row=idx, column=1, sticky="ew", padx=2, pady=2)
        form.columnconfigure(1, weight=1)

        def submit():
            try:
                payload = {
                    "produk_nama": vars_map["nama"].get().strip(),
                    "produk_satuan": vars_map["satuan"].get().strip() or "pcs",
                    "produk_kategori": int(vars_map["kategori"].get() or 1),
                    "produk_stok": int(vars_map["stok"].get() or 0),
                    "produk_hna": 0,
                    "produk_ppn": 0,
                    "produk_diskon_beli": 0,
                    "produk_diskon_jual": 0,
                    "produk_harga_modal": 0,
                    "produk_harga_jual": int(vars_map["harga"].get() or 0),
                    "produk_laba": 0,
                    "produk_keterangan": "",
                    "produk_edit": 1,
                    "produk_aktif": 1,
                    "produk_rak": "",
                    "produk_expired": "2027-12-31",
                }
            except ValueError:
                messagebox.showerror("Error", "Stok dan harga harus angka.")
                return

            if not payload["produk_nama"]:
                messagebox.showwarning("Peringatan", "Nama wajib diisi.")
                return
            if payload["produk_kategori"] <= 0:
                messagebox.showwarning("Peringatan", "Kategori wajib dipilih.")
                return

            def worker():
                try:
                    if mode == "create":
                        self._request_json("POST", "produk", payload=payload)
                    else:
                        produk_id = row.get("id")
                        self._request_json("PUT", f"produk/{produk_id}", payload=payload)
                    self.parent.after(0, lambda: self._after_mutation_success(win))
                except urllib.error.HTTPError as e:
                    err = e.read().decode("utf-8", errors="ignore")
                    self.parent.after(0, lambda: messagebox.showerror("HTTP Error", err or str(e)))
                except Exception as e:
                    self.parent.after(0, lambda: messagebox.showerror("Error", str(e)))

            threading.Thread(target=worker, daemon=True).start()

        action_bar = ttk.Frame(form)
        action_bar.grid(row=len(labels), column=0, columnspan=2, sticky="e", padx=2, pady=6)
        ttk.Button(action_bar, text="Batal", command=win.destroy).pack(side="right", padx=(2, 0))
        ttk.Button(action_bar, text="Simpan", command=submit).pack(side="right")

    def _after_mutation_success(self, win):
        win.destroy()
        self.load_page(self.barang_page)

    def delete_selected(self):
        selected = self._get_selected()
        if not selected:
            return
        produk_id = selected.get("id")
        if not produk_id:
            messagebox.showwarning("Peringatan", "ID produk tidak valid.")
            return
        if not messagebox.askyesno("Konfirmasi", f"Hapus produk ID {produk_id}?"):
            return

        def worker():
            try:
                self._request_json("DELETE", f"produk/{produk_id}")
                self.parent.after(0, lambda: self.load_page(self.barang_page))
            except urllib.error.HTTPError as e:
                err = e.read().decode("utf-8", errors="ignore")
                self.parent.after(0, lambda: messagebox.showerror("HTTP Error", err or str(e)))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", str(e)))

        threading.Thread(target=worker, daemon=True).start()
