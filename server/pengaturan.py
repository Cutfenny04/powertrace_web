"""
pengaturan.py — PENGATURAN (config.json)
----------------------------------------
Menyimpan profil tiap perangkat (jenis + ambang), perangkat yang sedang dipilih,
golongan tarif, dan panjang jendela analisis. Semua modul lain membaca
`config` dari sini. Saat mengubahnya, selalu pakai `with cfg_lock:`.
"""
import json
import threading
from pathlib import Path

from .data_perangkat import PRESETS, GOLONGAN

BASE = Path(__file__).resolve().parent.parent      # folder powertrace_web
CONFIG_PATH = BASE / "config.json"

DEFAULT_CONFIG = {
    "golongan": 4,             # id di GOLONGAN (R-1 1.300–2.200 VA)
    "jendela_sampel": 3,       # status dihitung dari 3 hasil baca sensor terakhir
    "perangkat_aktif": "laptop",
    "penyaring": "baru",       # "lama" / "baru" / "mati", lihat server/penyaring.py
    "batas_derau_w": 0.7,      # W, hasil ukur stopkontak kosong (analisis/analisis_derau.py)
    "profil": {
        "laptop": {"jenis": "laptop", **PRESETS["laptop"]["ambang"], "dikalibrasi": False},
        "kipas": {"jenis": "kipas", **PRESETS["kipas"]["ambang"], "dikalibrasi": False},
        "tv": {"jenis": "tv", **PRESETS["tv"]["ambang"], "dikalibrasi": False},
    },
}


def salin(obj):
    """Salinan dalam (deep copy) dict sederhana."""
    return json.loads(json.dumps(obj))


def tebak_jenis(nama):
    """Tebak jenis perangkat dari namanya, mis. 'laptop victus' -> laptop_gaming."""
    n = nama.lower()
    aturan = [
        ("laptop_gaming", ["victus", "gaming", "tuf", "legion", "rog", "omen", "nitro"]),
        ("macbook", ["macbook", "mac"]),
        ("charger_hp", ["charger", "hp ", "handphone", "ponsel"]),
        ("kipas", ["kipas", "fan"]),
        ("tv", ["tv", "televisi"]),
        ("monitor", ["monitor"]),
        ("proyektor", ["proyektor", "projector", "infocus"]),
        ("dispenser", ["dispenser"]),
        ("laptop", ["laptop", "notebook"]),
    ]
    for jenis, kata_kunci in aturan:
        if any(k in n for k in kata_kunci):
            return jenis
    return "lainnya"


def save_config(cfg):
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")


def load_config():
    """Baca config.json. Config versi lama otomatis disesuaikan (migrasi)."""
    cfg = None
    if CONFIG_PATH.exists():
        try:
            cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            cfg = None
    if not cfg:
        cfg = salin(DEFAULT_CONFIG)

    for k, v in DEFAULT_CONFIG.items():
        cfg.setdefault(k, salin(v))

    # --- migrasi dari versi lama ---
    if "tarif_per_kwh" in cfg:          # versi lama memakai tarif tunggal
        cfg.pop("tarif_per_kwh")
    cfg.pop("window_detik", None)        # versi lama: jendela dalam detik, kini dalam jumlah hasil baca
    for nama, p in cfg["profil"].items():
        p.pop("sleep", None)             # ambang "sleep" sudah tidak dipakai
        if "jenis" not in p:             # profil lama: pakai ambang bawaan jenisnya
            p["jenis"] = tebak_jenis(nama)
            p.update(PRESETS[p["jenis"]]["ambang"])
        for k in ("mati", "standby", "idle"):
            p.setdefault(k, PRESETS[p["jenis"]]["ambang"][k])
        p.setdefault("dikalibrasi", False)
    if cfg["perangkat_aktif"] not in cfg["profil"]:
        cfg["perangkat_aktif"] = next(iter(cfg["profil"]))

    save_config(cfg)
    return cfg


config = load_config()
cfg_lock = threading.Lock()


def tarif():
    """Tarif Rp/kWh untuk golongan yang sedang dipilih."""
    return next(g["tarif"] for g in GOLONGAN if g["id"] == config["golongan"])


def profil_publik(nama):
    """Gabungan profil perangkat + data preset-nya, untuk dikirim ke website."""
    p = config["profil"][nama]
    pre = PRESETS[p["jenis"]]
    return {
        "nama": nama, "jenis": p["jenis"], "label_jenis": pre["label"], "ikon": pre["ikon"],
        "ambang": {k: p[k] for k in ("mati", "standby", "idle")},
        "dikalibrasi": p["dikalibrasi"],
        "arti": pre["arti"], "referensi": pre["referensi"], "ambang_bawaan": pre["ambang"],
    }
