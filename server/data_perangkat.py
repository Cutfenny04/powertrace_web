"""
data_perangkat.py — DATA REFERENSI (tidak ada logika di sini)
-------------------------------------------------------------
Berisi:
  PRESETS  : jenis perangkat + ambang daya bawaan + arti tiap kondisi + sumber data
  GOLONGAN : tarif listrik PLN per golongan (Rp/kWh)

Kalau mau menambah jenis perangkat baru, cukup tambah satu entri di PRESETS.
Sumber angka: spreadsheet "Verifikasi Sumber Daya Perangkat POWERTRACE".
"""

# "Verifikasi Sumber Daya Perangkat POWERTRACE"). Kalibrasi tetap disarankan.
# Aturan:  daya < mati -> MATI | < standby -> STANDBY | < idle & stabil -> IDLE | lainnya -> AKTIF
# Bila standby == mati, kondisi STANDBY dilewati; bila idle == standby, IDLE dilewati.
PRESETS = {
    "laptop": {
        "label": "Laptop", "ikon": "laptop",
        "ambang": {"mati": 0.5, "standby": 2.0, "idle": 12.0},
        "arti": {"MATI": "Dimatikan, adaptor masih tercolok", "STANDBY": "Sleep / layar ditutup",
                 "IDLE": "Menyala, tidak dipakai", "AKTIF": "Sedang dipakai"},
        "referensi": "ENERGY STAR (ThinkPad 2026): off 0,1–0,2 W · sleep 0,6–1,2 W · idle 3,5–5,9 W",
        "demo": [("AKTIF", 30, 25, 6), ("IDLE", 20, 5.0, 0.25), ("STANDBY", 20, 0.8, 0.05), ("MATI", 15, 0.1, 0)],
    },
    "macbook": {
        "label": "MacBook", "ikon": "laptop",
        "ambang": {"mati": 0.25, "standby": 1.0, "idle": 12.0},
        "arti": {"MATI": "Dimatikan, adaptor tercolok", "STANDBY": "Sleep",
                 "IDLE": "Menyala, tidak dipakai", "AKTIF": "Sedang dipakai"},
        "referensi": "Notebookcheck (Air 15 M4, Pro 14 M4 Pro): off 0,16–0,17 · standby 0,3–0,34 · idle 2,2–11,6 · beban 34,5–98,1 W",
        "demo": [("AKTIF", 30, 32, 8), ("IDLE", 20, 4.8, 0.2), ("STANDBY", 20, 0.32, 0.02), ("MATI", 15, 0.17, 0)],
    },
    "laptop_gaming": {
        "label": "Laptop gaming", "ikon": "gaming",
        "ambang": {"mati": 0.5, "standby": 2.0, "idle": 25.0},
        "arti": {"MATI": "Dimatikan, adaptor tercolok", "STANDBY": "Sleep",
                 "IDLE": "Menyala, tidak dipakai", "AKTIF": "Dipakai / main game"},
        "referensi": "Notebookcheck (HP Victus, TUF A15, Legion Pro 5i): off 0,02–0,3 · standby 0,02–1,3 · idle 5–23 · game 113–252 W",
        "demo": [("AKTIF", 30, 135, 18), ("IDLE", 20, 12, 0.8), ("STANDBY", 20, 1.0, 0.05), ("MATI", 15, 0.1, 0)],
    },
    "tv": {
        "label": "TV LED", "ikon": "tv",
        "ambang": {"mati": 0.2, "standby": 3.0, "idle": 3.0},
        "arti": {"MATI": "Saklar mati", "STANDBY": "Dimatikan lewat remote",
                 "IDLE": "(tidak dipakai untuk TV)", "AKTIF": "Menyala"},
        "referensi": "Spesifikasi LG & Panasonic 32\": menyala 27–31 W · standby 0,3–0,5 W · networked standby 2 W",
        "demo": [("AKTIF", 30, 29, 1.5), ("STANDBY", 25, 0.5, 0.03), ("MATI", 15, 0.0, 0)],
    },
    "monitor": {
        "label": "Monitor", "ikon": "monitor",
        "ambang": {"mati": 0.3, "standby": 8.0, "idle": 8.0},
        "arti": {"MATI": "Saklar mati", "STANDBY": "Sleep (tidak ada sinyal)",
                 "IDLE": "(tidak dipakai untuk monitor)", "AKTIF": "Menyala"},
        "referensi": "LBNL (monitor LCD): off 0,31–3,5 · sleep 0,37–7,8 · menyala 1,9–55,5 W",
        "demo": [("AKTIF", 30, 22, 1.2), ("STANDBY", 25, 0.6, 0.05), ("MATI", 15, 0.0, 0)],
    },
    "kipas": {
        "label": "Kipas angin", "ikon": "kipas",
        "ambang": {"mati": 0.2, "standby": 1.5, "idle": 1.5},
        "arti": {"MATI": "Saklar mati", "STANDBY": "Menunggu remote (kipas berremote)",
                 "IDLE": "(tidak dipakai untuk kipas)", "AKTIF": "Berputar"},
        "referensi": "Panasonic F-MN304: rendah 25,2–30,8 W · tinggi 34,7–42,5 W · Brandson standby 0,32–0,62 W",
        "demo": [("AKTIF", 15, 28, 0.8), ("AKTIF", 15, 36, 0.8), ("AKTIF", 15, 42, 0.8), ("STANDBY", 15, 0.45, 0.03), ("MATI", 15, 0.0, 0)],
    },
    "charger_hp": {
        "label": "Charger HP", "ikon": "hp",
        "ambang": {"mati": 0.3, "standby": 0.3, "idle": 1.5},
        "arti": {"MATI": "Charger tanpa HP", "STANDBY": "(tidak dipakai untuk charger)",
                 "IDLE": "HP sudah penuh, masih tercolok", "AKTIF": "Sedang mengisi"},
        "referensi": "Regulasi UE 2019/1782: tanpa beban ≤ 0,10 W · LBNL: HP penuh 0,75–4,1 W · mengisi 0,3–7,5 W",
        "demo": [("AKTIF", 30, 5.2, 0.4), ("IDLE", 25, 0.9, 0.05), ("MATI", 15, 0.05, 0)],
    },
    "proyektor": {
        "label": "Proyektor", "ikon": "proyektor",
        "ambang": {"mati": 0.3, "standby": 5.0, "idle": 5.0},
        "arti": {"MATI": "Saklar mati", "STANDBY": "Standby",
                 "IDLE": "(tidak dipakai untuk proyektor)", "AKTIF": "Menyala"},
        "referensi": "Spesifikasi Epson (proyektor laser, 220–240 V): menyala 197–255 W · standby 0,5–2 W",
        "demo": [("AKTIF", 30, 205, 4), ("STANDBY", 25, 1.8, 0.05), ("MATI", 15, 0.0, 0)],
    },
    "dispenser": {
        "label": "Dispenser air", "ikon": "dispenser",
        "ambang": {"mati": 1.0, "standby": 1.0, "idle": 200.0},
        "arti": {"MATI": "Mati / air normal saja", "STANDBY": "(tidak dipakai untuk dispenser)",
                 "IDLE": "Hanya pendingin menyala", "AKTIF": "Pemanas menyala"},
        "referensi": "Toshiba galon bawah: pendingin 85–95 W · pemanas 420–460 W",
        "demo": [("AKTIF", 25, 440, 6), ("IDLE", 30, 90, 2), ("MATI", 15, 0.0, 0)],
    },
    "lainnya": {
        "label": "Perangkat lain", "ikon": "lain",
        "ambang": {"mati": 0.5, "standby": 3.0, "idle": 15.0},
        "arti": {"MATI": "Mati", "STANDBY": "Siaga", "IDLE": "Menyala, tidak dipakai", "AKTIF": "Sedang dipakai"},
        "referensi": "Belum ada data referensi. Lakukan kalibrasi dari hasil ukur sendiri.",
        "demo": [("AKTIF", 30, 30, 5), ("IDLE", 20, 9, 0.3), ("STANDBY", 20, 1.2, 0.05), ("MATI", 15, 0.0, 0)],
    },
}

GOLONGAN = [  # Tarif PLN triwulan IV 2025 (Rp/kWh) - ubah bila tarif berubah
    {"id": 1, "nama": "R-1 Subsidi 450 VA", "tarif": 415.00},
    {"id": 2, "nama": "R-1 Subsidi 900 VA", "tarif": 605.00},
    {"id": 3, "nama": "R-1 Non-Subsidi 900 VA", "tarif": 1352.00},
    {"id": 4, "nama": "R-1 Non-Subsidi 1.300–2.200 VA", "tarif": 1444.70},
    {"id": 5, "nama": "R-2 3.500–5.500 VA", "tarif": 1699.53},
    {"id": 6, "nama": "R-3 ≥ 6.600 VA", "tarif": 1699.53},
    {"id": 7, "nama": "B-1/B-2 Bisnis", "tarif": 1444.70},
    {"id": 8, "nama": "B-3 Bisnis > 200.000 VA", "tarif": 1035.78},
]
