"""
api.py — ALAMAT WEBSITE (Flask)
-------------------------------
GET    /                     halaman dashboard
GET    /api/latest           data sampel terakhir + status
GET    /api/history          semua sampel N menit terakhir (untuk grafik)
GET    /api/summary          energi, biaya, lama tiap kondisi
GET    /api/config           profil perangkat, preset, golongan tarif
POST   /api/perangkat        pilih / tambah perangkat {nama, jenis}
DELETE /api/perangkat/<nama> hapus perangkat
POST   /api/ambang           ubah ambang manual / kembalikan ke bawaan
POST   /api/kalibrasi        hitung ambang dari hasil rekam
POST   /api/golongan         ganti golongan tarif
POST   /api/reset-energi     reset counter energi PZEM
GET    /api/export.csv       unduh semua data
GET    /api/penanda          penanda kejadian di grafik
POST   /api/penanda          tambah penanda {teks, ts?}
DELETE /api/penanda/<id>     hapus penanda
"""
import time

from flask import Flask, jsonify, request, send_from_directory

from . import database, sumber_data
from .data_perangkat import PRESETS, GOLONGAN
from .klasifikasi import latest, jendela
from .pengaturan import (BASE, config, cfg_lock, save_config, tarif,
                         tebak_jenis, profil_publik)

app = Flask(__name__, static_folder=str(BASE / "static"))


def gagal(pesan, kode=400):
    return jsonify(ok=False, pesan=pesan), kode


# ------------------------------------------------------------ baca data
@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.get("/api/latest")
def api_latest():
    return jsonify(latest)


@app.get("/api/history")
def api_history():
    menit = float(request.args.get("menit", 5))
    terakhir = request.args.get("terakhir") == "1"
    return jsonify(database.riwayat(menit, request.args.get("perangkat"), terakhir))


@app.get("/api/summary")
def api_summary():
    menit = float(request.args.get("menit", 60 * 24))
    t = tarif()
    return jsonify({"tarif_per_kwh": t, "perangkat": database.ringkasan(menit, t)})


@app.get("/api/config")
def get_config():
    with cfg_lock:
        return jsonify({
            "perangkat_aktif": config["perangkat_aktif"],
            "window_detik": config["window_detik"],
            "golongan": config["golongan"], "daftar_golongan": GOLONGAN, "tarif_per_kwh": tarif(),
            "profil": [profil_publik(n) for n in config["profil"]],
            "presets": [{"jenis": k, "label": v["label"], "ikon": v["ikon"], "ambang": v["ambang"],
                         "referensi": v["referensi"], "arti": v["arti"]} for k, v in PRESETS.items()],
        })


@app.get("/api/export.csv")
def export_csv():
    return app.response_class(database.semua_csv(), mimetype="text/csv",
                              headers={"Content-Disposition": "attachment; filename=powertrace.csv"})


# ------------------------------------------------------------ penanda kejadian
@app.get("/api/penanda")
def get_penanda():
    menit = float(request.args.get("menit", 60))
    with cfg_lock:
        perangkat = request.args.get("perangkat") or config["perangkat_aktif"]
    return jsonify(database.daftar_penanda(menit, perangkat))


@app.post("/api/penanda")
def post_penanda():
    """{teks, ts?} -> penanda untuk perangkat aktif. ts kosong = sekarang."""
    b = request.json or {}
    teks = str(b.get("teks", "")).strip()[:60]
    if not teks:
        return gagal("Tulis keterangan penandanya dulu")
    try:
        ts = float(b.get("ts") or time.time())
    except (TypeError, ValueError):
        return gagal("Waktu penanda tidak valid")
    with cfg_lock:
        perangkat = config["perangkat_aktif"]
    pid = database.tambah_penanda(ts, perangkat, teks)
    return jsonify(ok=True, id=pid)


@app.delete("/api/penanda/<int:pid>")
def delete_penanda(pid):
    return jsonify(ok=True) if database.hapus_penanda(pid) else gagal("Penanda tidak ditemukan", 404)


# ------------------------------------------------------------ perangkat
@app.post("/api/perangkat")
def set_perangkat():
    body = request.json or {}
    nama = body.get("nama", "").strip().lower()[:30]
    if not nama:
        return gagal("Nama perangkat kosong")
    with cfg_lock:
        if nama not in config["profil"]:
            jenis = body.get("jenis") if body.get("jenis") in PRESETS else tebak_jenis(nama)
            config["profil"][nama] = {"jenis": jenis, **PRESETS[jenis]["ambang"], "dikalibrasi": False}
        config["perangkat_aktif"] = nama
        jendela.clear()
        save_config(config)
    return jsonify(ok=True, perangkat=nama)


@app.delete("/api/perangkat/<nama>")
def hapus_perangkat(nama):
    with cfg_lock:
        if nama not in config["profil"] or len(config["profil"]) <= 1:
            return gagal("Perangkat tidak bisa dihapus")
        del config["profil"][nama]
        if config["perangkat_aktif"] == nama:
            config["perangkat_aktif"] = next(iter(config["profil"]))
            jendela.clear()
        save_config(config)
    return jsonify(ok=True)


# ------------------------------------------------------------ ambang & kalibrasi
@app.post("/api/ambang")
def set_ambang():
    """{nama, mati, standby, idle} atau {nama, reset: true}."""
    b = request.json or {}
    with cfg_lock:
        p = config["profil"].get(b.get("nama"))
        if not p:
            return gagal("Perangkat tidak ditemukan", 404)
        if b.get("reset"):
            p.update(PRESETS[p["jenis"]]["ambang"], dikalibrasi=False)
        else:
            try:
                m, s, i = float(b["mati"]), float(b["standby"]), float(b["idle"])
            except (KeyError, TypeError, ValueError):
                return gagal("Ambang harus angka")
            if not (0 <= m <= s <= i):
                return gagal("Urutan harus: mati ≤ standby ≤ idle")
            p.update(mati=m, standby=s, idle=i, dikalibrasi=True)
        jendela.clear()
        save_config(config)
    return jsonify(ok=True, profil=profil_publik(b["nama"]))


def hitung_ambang(level):
    """level = {MATI: W, STANDBY: W, IDLE: W, AKTIF: W} hasil rekam (boleh sebagian).
    Ambang = titik tengah antara dua kondisi bersebelahan yang direkam.
    Mengembalikan (mati, standby, idle) atau melempar ValueError."""
    lv = dict(level)
    if "AKTIF" not in lv or len(lv) < 2:
        raise ValueError("Rekam minimal kondisi AKTIF dan satu kondisi lain")
    lv.setdefault("MATI", 0.0)                         # tidak direkam = 0 W
    urut = [k for k in ("MATI", "STANDBY", "IDLE", "AKTIF") if k in lv]
    if any(lv[a] >= lv[b] for a, b in zip(urut, urut[1:])):
        raise ValueError("Daya tiap kondisi harus naik: MATI < STANDBY < IDLE < AKTIF")

    def batas_setelah(kondisi):
        k = urut.index(kondisi)
        return round((lv[urut[k]] + lv[urut[k + 1]]) / 2, 2)

    m = batas_setelah("MATI")
    s = batas_setelah("STANDBY") if "STANDBY" in lv else m
    i = batas_setelah("IDLE") if "IDLE" in lv else s
    return m, s, i


@app.post("/api/kalibrasi")
def kalibrasi():
    b = request.json or {}
    try:
        level = {k: float(v) for k, v in (b.get("level") or {}).items() if v is not None}
        m, s, i = hitung_ambang(level)
    except ValueError as ex:
        return gagal(str(ex))
    with cfg_lock:
        p = config["profil"].get(b.get("nama"))
        if not p:
            return gagal("Perangkat tidak ditemukan", 404)
        p.update(mati=m, standby=s, idle=i, dikalibrasi=True)
        jendela.clear()
        save_config(config)
    return jsonify(ok=True, profil=profil_publik(b["nama"]))


# ------------------------------------------------------------ tarif & energi
@app.post("/api/golongan")
def set_golongan():
    g = int((request.json or {}).get("golongan", 4))
    if g not in [x["id"] for x in GOLONGAN]:
        return gagal("Golongan tidak dikenal")
    with cfg_lock:
        config["golongan"] = g
        save_config(config)
    return jsonify(ok=True, tarif=tarif())


@app.post("/api/reset-energi")
def reset_energi():
    if sumber_data.serial_port:
        sumber_data.serial_port.write(b"RESET\n")
        return jsonify(ok=True)
    return gagal("Mode demo / Arduino tidak terhubung")
