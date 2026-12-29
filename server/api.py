"""
api.py — ALAMAT WEBSITE (Flask)
-------------------------------
GET    /                     halaman dashboard
GET    /api/sesi             perlu kata sandi? sudah masuk?
POST   /api/masuk            masuk sebagai pengelola {sandi}
POST   /api/keluar           keluar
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
POST   /api/kirim            (mode hosting) laptop mengirim sampel, perlu token
GET    /api/penanda          penanda kejadian di grafik
POST   /api/penanda          tambah penanda {teks, ts?}
DELETE /api/penanda/<id>     hapus penanda
"""
import hmac
import os
import time

from flask import Flask, jsonify, request, send_from_directory, session

from . import database, sumber_data
from .data_perangkat import PRESETS, GOLONGAN
from .klasifikasi import latest, jendela, handle_reading
from .pengaturan import (BASE, config, cfg_lock, save_config, tarif,
                         tebak_jenis, profil_publik)

app = Flask(__name__, static_folder=str(BASE / "static"))
app.secret_key = os.urandom(24)          # kunci sesi baru tiap server dijalankan
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# ---- kata sandi pengelola (dipakai saat web dibuka lewat link publik)
# Tanpa sandi: semua tombol bebas dipakai (seperti biasa di laptop sendiri).
# Dengan sandi: siapa saja bisa MELIHAT, tapi tombol yang mengubah data
# (tambah/hapus perangkat, kalibrasi, ambang, penanda, tarif, reset) perlu masuk dulu.
SANDI = None
TOKEN = os.environ.get("POWERTRACE_TOKEN") or None   # kunci laptop pengirim (mode hosting)
_gagal = {}                              # ip -> [jumlah gagal, waktu terakhir]
_perintah = []                           # perintah untuk Arduino yang dititipkan ke laptop pengirim


def atur_sandi(sandi):
    global SANDI
    SANDI = sandi or None


def _ip():
    return request.headers.get("CF-Connecting-IP") or request.remote_addr or "-"


@app.before_request
def jaga_tombol_pengubah():
    if SANDI and request.method in ("POST", "DELETE") and request.path.startswith("/api/") \
            and request.path not in ("/api/masuk", "/api/keluar", "/api/kirim") and not session.get("pengelola"):
        return gagal("Masuk sebagai pengelola dulu", 401)


def gagal(pesan, kode=400):
    return jsonify(ok=False, pesan=pesan), kode


# ------------------------------------------------------------ masuk / keluar
@app.get("/api/sesi")
def sesi():
    return jsonify(perlu_sandi=bool(SANDI), pengelola=bool(session.get("pengelola")) or not SANDI)


@app.post("/api/masuk")
def masuk():
    if not SANDI:
        return jsonify(ok=True)
    n, t = _gagal.get(_ip(), [0, 0])
    if n >= 5 and time.time() - t < 60:
        return gagal("Terlalu banyak percobaan. Tunggu 1 menit.", 429)
    if hmac.compare_digest(str((request.json or {}).get("sandi", "")).encode(), SANDI.encode()):
        _gagal.pop(_ip(), None)
        session["pengelola"] = True
        return jsonify(ok=True)
    _gagal[_ip()] = [n + 1, time.time()]
    time.sleep(1)                        # memperlambat tebak-tebakan
    return gagal("Kata sandi salah", 401)


@app.post("/api/keluar")
def keluar():
    session.pop("pengelola", None)
    return jsonify(ok=True)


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
    sejak = request.args.get("sejak", type=float)
    return jsonify(database.riwayat(menit, request.args.get("perangkat"), terakhir, sejak))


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
            "jendela_sampel": config["jendela_sampel"],
            "golongan": config["golongan"], "daftar_golongan": GOLONGAN, "tarif_per_kwh": tarif(),
            "penyaring": config.get("penyaring", "baru"), "batas_derau_w": config.get("batas_derau_w", 0.7),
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
    if TOKEN:                            # mode hosting: dititipkan ke laptop pengirim
        _perintah.append("RESET")
        return jsonify(ok=True, pesan="Perintah reset dikirim saat laptop mengirim data berikutnya")
    return gagal("Mode demo / Arduino tidak terhubung")


# ------------------------------------------------------------ mode hosting
@app.post("/api/kirim")
def kirim():
    """Laptop (kirim_ke_hosting.py) mengirim satu atau beberapa sampel:
    {"sampel": [{"ts":..., "v":..., "i":..., "p":..., "e":..., "f":..., "pf":...}, ...]}
    Jawaban: status terakhir (untuk LCD) + perintah untuk Arduino (mis. RESET)."""
    if not TOKEN:
        return gagal("Server ini tidak menerima kiriman (POWERTRACE_TOKEN belum diisi)", 403)
    if not hmac.compare_digest(request.headers.get("X-Token", "").encode(), TOKEN.encode()):
        return gagal("Token salah", 403)
    sampel = sorted(((request.json or {}).get("sampel") or [])[-600:], key=lambda x: x.get("ts", 0))
    # Jam laptop dan jam server hosting bisa selisih beberapa detik. Sampel terakhir di paket
    # baru saja dibaca, jadi selisihnya dipakai untuk menggeser semua waktu ke jam server
    # (jarak antar-hasil baca tetap sama persis).
    geser = 0.0
    if sampel and sampel[-1].get("ts"):
        geser = time.time() - float(sampel[-1]["ts"])
    for r in sampel:
        if "p" not in r:
            continue
        ts = r.pop("ts", None)
        ts = float(ts) + geser if ts else None
        if r.get("ulang"):              # bukan hasil baca baru, cukup tanda alat masih hidup
            latest["ts"] = float(ts) if ts else time.time()
            continue
        handle_reading(sumber_data.buang_noise(r), ts)
    latest["sumber"] = "Hosting · data dari laptop pengirim"
    perintah = list(_perintah)
    _perintah.clear()
    return jsonify(ok=True, status=latest.get("status"), perintah=perintah)
