# pip install requests
import requests

BASE_URL = "http://localhost:8000"  # ganti sesuai server kamu
TOKEN = "ISI_TOKEN_KAMU"            # kalau endpoint diproteksi middleware token
TIMEOUT = 15

session = requests.Session()
session.headers.update({
    "Accept": "application/json",
    "Content-Type": "application/json",
    # Komentari baris ini jika endpoint produk belum diproteksi token
    "Authorization": f"Bearer {TOKEN}",
})

def list_produk(page=1, limit=10):
    url = f"{BASE_URL}/api/produk"
    r = session.get(url, params={"page": page, "limit": limit}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def list_semua_produk():
    url = f"{BASE_URL}/api/produk/semua"
    r = session.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def search_produk(q):
    url = f"{BASE_URL}/api/produk/search"
    r = session.get(url, params={"q": q}, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def detail_produk(produk_id):
    url = f"{BASE_URL}/api/produk/{produk_id}"
    r = session.get(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def tambah_produk():
    url = f"{BASE_URL}/api/produk"
    payload = {
        "produk_kode": "PRD-001",
        "produk_nama": "Contoh Produk",
        "produk_satuan": "pcs",
        "produk_kategori": 1,
        "produk_stok": 10,
        "produk_hna": 10000,
        "produk_ppn": 0,
        "produk_diskon_beli": 0,
        "produk_diskon_jual": 0,
        "produk_harga_modal": 12000,
        "produk_harga_jual": 15000,
        "produk_laba": 3000,
        "produk_keterangan": "produk dari python",
        "produk_edit": 1,
        "produk_aktif": 1,
        "produk_rak": "gudang",
        "produk_expired": "2026-12-31",
        # opsional: server akan download gambar dari URL ini lalu simpan webp
        "imageUrl": "https://via.placeholder.com/300"
    }
    r = session.post(url, json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def update_produk(produk_id):
    url = f"{BASE_URL}/api/produk/{produk_id}"
    payload = {
        "produk_nama": "Contoh Produk Update",
        "produk_satuan": "pcs",
        "produk_kategori": 1,
        "produk_stok": 25,
        "produk_hna": 10000,
        "produk_ppn": 0,
        "produk_diskon_beli": 0,
        "produk_diskon_jual": 0,
        "produk_harga_modal": 13000,
        "produk_harga_jual": 17000,
        "produk_laba": 4000,
        "produk_keterangan": "update dari python",
        "produk_edit": 1,
        "produk_aktif": 1,
        "produk_rak": "rak-a",
        "produk_expired": "2027-01-31",
        # opsional
        # "imageUrl": "https://via.placeholder.com/300"
    }
    r = session.put(url, json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def hapus_produk(produk_id):
    url = f"{BASE_URL}/api/produk/{produk_id}"
    r = session.delete(url, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

if __name__ == "__main__":
    try:
        print("LIST:", list_produk())
        print("SEARCH:", search_produk("contoh"))
        created = tambah_produk()
        print("CREATE:", created)

        new_id = created.get("produk_id")
        if new_id:
            print("DETAIL:", detail_produk(new_id))
            print("UPDATE:", update_produk(new_id))
            print("DELETE:", hapus_produk(new_id))

    except requests.HTTPError as e:
        print("HTTP ERROR:", e.response.status_code, e.response.text)
    except Exception as e:
        print("ERROR:", str(e))
