import json
import threading
import urllib.error
import urllib.request
from urllib.parse import urlencode, urljoin
import tkinter as tk
from tkinter import ttk, messagebox


class MasterDataPage:
    def __init__(
        self,
        parent,
        api_base_url,
        base_dir,
        title,
        endpoint,
        singular_label,
        id_keys,
        name_keys,
        search_endpoint=None,
        code_keys=None,
        payload_name_key=None,
        payload_code_key=None,
    ):
        self.parent = parent
        self.api_base_url = api_base_url
        self.base_dir = base_dir
        self.title = title
        self.endpoint = endpoint.strip("/")
        self.search_endpoint = (search_endpoint or f"{self.endpoint}/search").strip("/")
        self.singular_label = singular_label
        self.id_keys = list(id_keys or ["id"])
        self.name_keys = list(name_keys or ["nama"])
        self.code_keys = list(code_keys or [])
        self.payload_name_key = payload_name_key or (self.name_keys[0] if self.name_keys else "nama")
        self.payload_code_key = payload_code_key or (self.code_keys[0] if self.code_keys else "kode")
        self.token = self._load_token()
        self.loaded_once = False
        self.rows = []
        self.row_map = {}
        self.search_query = ""
        self._search_after_id = None

        self._build_ui()

    def _build_ui(self):
        self.main = ttk.Frame(self.parent, style="Content.TFrame")
        self.main.pack(fill="both", expand=True)

        style = ttk.Style()
        style.configure("MasterAction.TButton", font=("Segoe UI", 9, "bold"), padding=(6, 1))

        top = ttk.Frame(self.main, style="Topbar.TFrame", height=30)
        top.pack(side="top", fill="x")
        top.pack_propagate(False)

        ttk.Label(top, text=self.title, font=("Segoe UI", 10, "bold")).pack(side="left", padx=(6, 4))

        self.search_var = tk.StringVar()
        search_entry = ttk.Entry(top, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(2, 1), pady=2)
        search_entry.bind("<Return>", lambda _e: self.search())
        search_entry.bind("<KeyRelease>", self._on_search_realtime)

        ttk.Button(top, text="Cari", style="MasterAction.TButton", command=self.search).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Reset", style="MasterAction.TButton", command=self.reset_search).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Tambah", style="MasterAction.TButton", command=self.open_create_dialog).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Edit", style="MasterAction.TButton", command=self.open_edit_dialog).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Hapus", style="MasterAction.TButton", command=self.delete_selected).pack(side="left", padx=1, pady=2)
        ttk.Button(top, text="Refresh", style="MasterAction.TButton", command=self.reload).pack(side="left", padx=1, pady=2)

        wrap = ttk.Frame(self.main, style="Content.TFrame")
        wrap.pack(side="top", fill="both", expand=True)

        self.columns = ("id", "kode", "nama")
        self.table = ttk.Treeview(wrap, columns=self.columns, show="headings")
        self.table.heading("id", text="ID")
        self.table.heading("kode", text="Kode")
        self.table.heading("nama", text=f"Nama {self.singular_label}")
        self.table.column("id", width=90, anchor="w")
        self.table.column("kode", width=180, anchor="w")
        self.table.column("nama", width=460, anchor="w")
        self.table.pack(side="left", fill="both", expand=True)

        scroll = ttk.Scrollbar(wrap, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")

        self.status_var = tk.StringVar(value="Siap.")
        ttk.Label(self.main, textvariable=self.status_var).pack(side="bottom", anchor="w", padx=6, pady=4)

    def on_show(self):
        if not self.loaded_once:
            self.reload()

    def reload(self):
        def worker():
            try:
                rows = self.fetch_rows(self.search_query)
                self.parent.after(0, lambda: self.render_rows(rows))
            except Exception as e:
                self.parent.after(0, lambda err=str(e): messagebox.showerror("Error", f"Gagal memuat data {self.singular_label.lower()}:\n{err}"))

        threading.Thread(target=worker, daemon=True).start()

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
        url = urljoin(base, endpoint.strip("/"))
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

    def _extract_items(self, payload):
        if isinstance(payload, list):
            return payload
        if isinstance(payload, dict):
            for key in ("data", "items", "results", "rows", self.endpoint):
                value = payload.get(key)
                if isinstance(value, list):
                    return value
        return []

    def fetch_rows(self, query):
        payload = None
        q = query.strip() if query else ""

        if q:
            try:
                payload = self._request_json("GET", self.search_endpoint, params={"q": q})
            except Exception:
                payload = None

        if payload is None:
            payload = self._request_json("GET", self.endpoint)

        items = self._extract_items(payload)
        rows = []
        for item in items:
            if not isinstance(item, dict):
                continue

            item_id = ""
            for key in self.id_keys:
                if item.get(key) is not None:
                    item_id = item.get(key)
                    break

            item_name = ""
            for key in self.name_keys:
                val = item.get(key)
                if isinstance(val, str) and val.strip():
                    item_name = val.strip()
                    break
                if val is not None and not item_name:
                    item_name = str(val)

            item_code = ""
            for key in self.code_keys:
                val = item.get(key)
                if isinstance(val, str) and val.strip():
                    item_code = val.strip()
                    break
                if val is not None and not item_code:
                    item_code = str(val)

            rows.append(
                {
                    "id": item_id,
                    "kode": item_code,
                    "nama": item_name,
                    "_raw": item,
                }
            )

        if q:
            ql = q.lower()
            rows = [r for r in rows if ql in f"{r['id']} {r['kode']} {r['nama']}".lower()]

        return rows

    def render_rows(self, rows):
        self.loaded_once = True
        self.rows = rows
        self.row_map = {}
        for iid in self.table.get_children():
            self.table.delete(iid)
        for row in rows:
            iid = self.table.insert("", "end", values=(row["id"], row["kode"], row["nama"]))
            self.row_map[iid] = row
        self.status_var.set(f"Total data: {len(rows)}")

    def search(self):
        self.search_query = self.search_var.get().strip()
        self.reload()

    def reset_search(self):
        self.search_var.set("")
        self.search_query = ""
        self.reload()

    def _on_search_realtime(self, _event):
        if self._search_after_id is not None:
            self.parent.after_cancel(self._search_after_id)
        self._search_after_id = self.parent.after(300, self.search)

    def _get_selected(self):
        sel = self.table.selection()
        if not sel:
            messagebox.showwarning("Peringatan", f"Pilih data {self.singular_label.lower()} terlebih dahulu.")
            return None
        return self.row_map.get(sel[0])

    def open_create_dialog(self):
        self._open_form_dialog(mode="create")

    def open_edit_dialog(self):
        selected = self._get_selected()
        if not selected:
            return
        self._open_form_dialog(mode="edit", row=selected)

    def _open_form_dialog(self, mode, row=None):
        win = tk.Toplevel(self.parent)
        win.title(f"Tambah {self.singular_label}" if mode == "create" else f"Edit {self.singular_label}")
        win.geometry("520x220")
        win.transient(self.parent.winfo_toplevel())
        win.grab_set()

        frm = ttk.Frame(win, padding=12)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(1, weight=1)

        raw = row.get("_raw", {}) if row else {}
        initial_code = row.get("kode", "") if row else ""

        name_var = tk.StringVar(value=row.get("nama", "") if row else "")
        code_var = tk.StringVar(value=initial_code)

        next_row = 0
        if self.code_keys:
            ttk.Label(frm, text="Kode").grid(row=next_row, column=0, sticky="w", padx=2, pady=4)
            code_entry = ttk.Entry(frm, textvariable=code_var)
            code_entry.grid(row=next_row, column=1, sticky="ew", padx=2, pady=4)
            if mode == "create":
                code_entry.configure(state="disabled")
            next_row += 1

        ttk.Label(frm, text=f"Nama {self.singular_label}").grid(row=next_row, column=0, sticky="w", padx=2, pady=4)
        ttk.Entry(frm, textvariable=name_var).grid(row=next_row, column=1, sticky="ew", padx=2, pady=4)

        def submit():
            nama = name_var.get().strip()
            if not nama:
                messagebox.showwarning("Peringatan", f"Nama {self.singular_label.lower()} wajib diisi.", parent=win)
                return

            payload = {self.payload_name_key: nama}

            if self.code_keys and mode == "edit":
                code_value = code_var.get().strip()
                if not code_value:
                    for key in self.code_keys:
                        if isinstance(raw.get(key), str) and raw.get(key).strip():
                            code_value = raw.get(key).strip()
                            break
                if code_value:
                    payload[self.payload_code_key] = code_value

            def worker():
                try:
                    if mode == "create":
                        self._request_json("POST", self.endpoint, payload=payload)
                    else:
                        row_id = row.get("id")
                        if row_id in ("", None):
                            raise RuntimeError("ID data tidak valid.")
                        self._request_json("PUT", f"{self.endpoint}/{row_id}", payload=payload)
                    self.parent.after(0, lambda: self._after_mutation_success(win))
                except urllib.error.HTTPError as e:
                    body = e.read().decode("utf-8", errors="ignore")
                    self.parent.after(0, lambda: messagebox.showerror("HTTP Error", body or str(e), parent=win))
                except Exception as e:
                    self.parent.after(0, lambda: messagebox.showerror("Error", str(e), parent=win))

            threading.Thread(target=worker, daemon=True).start()

        action = ttk.Frame(frm)
        action.grid(row=next_row + 1, column=0, columnspan=2, sticky="e", padx=2, pady=(10, 0))
        ttk.Button(action, text="Batal", command=win.destroy).pack(side="right", padx=(4, 0))
        ttk.Button(action, text="Simpan", command=submit).pack(side="right")

    def _after_mutation_success(self, win):
        win.destroy()
        self.reload()

    def delete_selected(self):
        selected = self._get_selected()
        if not selected:
            return
        row_id = selected.get("id")
        if row_id in ("", None):
            messagebox.showwarning("Peringatan", "ID data tidak valid.")
            return

        if not messagebox.askyesno("Konfirmasi", f"Hapus {self.singular_label.lower()} ID {row_id}?"):
            return

        def worker():
            try:
                self._request_json("DELETE", f"{self.endpoint}/{row_id}")
                self.parent.after(0, self.reload)
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", errors="ignore")
                self.parent.after(0, lambda: messagebox.showerror("HTTP Error", body or str(e)))
            except Exception as e:
                self.parent.after(0, lambda: messagebox.showerror("Error", str(e)))

        threading.Thread(target=worker, daemon=True).start()
