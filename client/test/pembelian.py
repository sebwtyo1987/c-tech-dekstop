# pip install requests
import requests

BASE_URL = "http://localhost:8000"   # sesuaikan
TOKEN = "ISI_TOKEN_KAMU"             # kalau endpoint diproteksi middleware
TIMEOUT = 20

session = requests.Session()
session.headers.update({
    "Accept": "application/json",
    "Content-Type": "application/json",
    # komentar baris ini jika tidak pakai token middleware
    "Authorization": f"Bearer {TOKEN}",
})

def get_all_pembelian():
    r = session.get(f"{BASE_URL}/api/pembelian", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def get_pembelian_by_id(invoice_id: int):
    r = session.get(f"{BASE_URL}/api/pembelian/{invoice_id}", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def create_pembelian():
    payload = {
        "nomor": "PB-20260307-001",
        "tanggal": "2026-03-07",
        "suplier_id": 1,
        "gudang_id": 1,
        "sub_total": 120000,
        "diskon": 5,
        "ppn": 11,
        "total": 126000,

        # wajib array dan panjangnya sama
        "transaksi_produk": [1, 2],
        "transaksi_harga": [50000, 70000],
        "transaksi_jumlah": [1, 1],
        "transaksi_diskon": [5, 0],
        "transaksi_total": [52500, 73500],
        "transaksi_expired": ["2027-01-01", "2027-06-01"],
    }

    r = session.post(f"{BASE_URL}/api/pembelian", json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def update_pembelian(invoice_id: int):
    payload = {
        "tanggal": "2026-03-08",
        "suplier_id": 1,
        "gudang_id": 1,
        "sub_total": 200000,
        "diskon": 10,
        "ppn": 11,
        "total": 199800,

        # wajib array dan panjangnya sama
        "transaksi_produk": [1, 3],
        "transaksi_harga": [80000, 120000],
        "transaksi_jumlah": [1, 1],
        "transaksi_diskon": [10, 0],
        "transaksi_total": [79200, 132000],
        "transaksi_expired": ["2027-02-01", "2027-12-01"],
    }

    r = session.put(f"{BASE_URL}/api/pembelian/{invoice_id}", json=payload, timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

def delete_pembelian(invoice_id: int):
    r = session.delete(f"{BASE_URL}/api/pembelian/{invoice_id}", timeout=TIMEOUT)
    r.raise_for_status()
    return r.json()

if __name__ == "__main__":
    try:
        print("ALL:", get_all_pembelian())

        created = create_pembelian()
        print("CREATE:", created)

        new_id = created.get("id")
        if new_id:
            print("DETAIL:", get_pembelian_by_id(new_id))
            print("UPDATE:", update_pembelian(new_id))
            print("DELETE:", delete_pembelian(new_id))

    except requests.HTTPError as e:
        print("HTTP ERROR:", e.response.status_code, e.response.text)
    except Exception as e:
        print("ERROR:", str(e))
