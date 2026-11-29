"""
POWERTRACE - Server laptop (Python)
- Membaca JSON dari Arduino lewat USB Serial (atau mode --demo tanpa hardware)
- Mengklasifikasi kondisi perangkat (MATI / STANDBY / IDLE / AKTIF)
- Mengirim status balik ke Arduino untuk ditampilkan di LCD 16x2
- Menyimpan ke SQLite, menyajikan dashboard web di http://localhost:8080

Install : pip install flask pyserial
Jalankan: python powertrace.py --port COM3          (Windows)
          python powertrace.py --port /dev/ttyACM0  (Linux)
          python powertrace.py --demo               (tanpa hardware, untuk latihan/presentasi)
"""
import argparse, json, math, random, sqlite3, statistics, threading, time
from collections import deque
from pathlib import Path
from flask import Flask, jsonify, request, send_from_directory

BASE = Path(__file__).parent
DB_PATH = BASE / "powertrace.db"
CONFIG_PATH = BASE / "config.json"

DEFAULT_CONFIG = {
    "tarif_per_kwh": 1444.70,   # Rp/kWh - CEK tarif PLN terbaru untuk golongan rumah Anda
    "perangkat_aktif": "laptop",
    "window_detik": 5,           # panjang jendela analisis pola (detik)
    "profil": {
        # Ambang (watt) diisi dari hasil KALIBRASI masing-masing perangkat.
        # Urutan cek: mati -> standby -> idle -> aktif
        #   daya < mati                      -> MATI
        #   daya < standby                   -> STANDBY (tidak dipakai, masih menarik daya)
        #   daya < idle dan stabil           -> IDLE    (menyala tapi tidak dipakai)
        #   selain itu (tinggi/berfluktuasi) -> AKTIF   (sedang dipakai)
        # Perangkat tanpa mode standby/idle: samakan ambangnya (contoh kipas).
        "laptop": {"mati": 0.5, "standby": 3.0, "idle": 15.0},
        "tv":     {"mati": 0.3, "standby": 3.0, "idle": 3.0},
        "kipas":  {"mati": 0.5, "standby": 0.5, "idle": 0.5},
    },
}

# ---------------------------------------------------------------- config & db
def load_config():
    if CONFIG_PATH.exists():
        cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        # config lama (5 kondisi, punya ambang "sleep") -> ganti ke format 4 kondisi
        if not any("sleep" in p for p in cfg.get("profil", {}).values()):
            return cfg
        print("[i] config.json format lama (5 kondisi) diganti ke 4 kondisi")
    CONFIG_PATH.write_text(json.dumps(DEFAULT_CONFIG, indent=2), encoding="utf-8")
    return json.loads(json.dumps(DEFAULT_CONFIG))

config = load_config()
db_lock = threading.Lock()

def db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("""CREATE TABLE IF NOT EXISTS readings(
        ts REAL, perangkat TEXT, v REAL, i REAL, p REAL, e REAL,
        f REAL, pf REAL, status TEXT)""")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_ts ON readings(ts)")
    return conn

conn = db()

# ---------------------------------------------------------------- klasifikasi
window = deque()
latest = {"status": "MENUNGGU DATA", "ts": None}

def classify(samples, profil):
    """Klasifikasi berbasis aturan (rule-based) dari pola daya jendela terakhir.
    - level     = median daya: tidak terseret lonjakan sesaat, langsung pindah
                  saat kondisi berubah (rata-rata akan melewati level di antaranya).
    - fluktuasi = median selisih antar-sampel berurutan: tinggi bila daya naik-turun
                  terus (perangkat dipakai), tetap kecil bila hanya ada satu
                  perpindahan kondisi (mis. IDLE -> STANDBY).
    Hasilnya PERKIRAAN, bukan pembacaan kondisi internal perangkat."""
    powers = [s["p"] for s in samples if s.get("p") is not None]
    if not powers:
        return "TIDAK ADA DATA", 0.0, 0.0
    level = statistics.median_low(powers)   # median_low: tidak membuat nilai "di antara" dua kondisi
    diffs = [abs(b - a) for a, b in zip(powers, powers[1:])]
    fluk = statistics.median(diffs) if diffs else 0.0
    if level < profil["mati"]:
        status = "MATI"
    elif level < profil["standby"]:
        status = "STANDBY"
    elif level < profil["idle"] and fluk < 0.15 * max(level, 1):
        status = "IDLE"          # daya rendah dan stabil
    else:
        status = "AKTIF"         # daya tinggi atau berfluktuasi (sedang dipakai)
    return status, level, fluk

def handle_reading(r):
    now = time.time()
    r["ts"] = now
    window.append(r)
    while window and now - window[0]["ts"] > config["window_detik"]:
        window.popleft()
    nama = config["perangkat_aktif"]
    profil = config["profil"].get(nama, next(iter(config["profil"].values())))
    status, level, fluk = classify(list(window), profil)
    latest.update(r, status=status, p_level=round(level, 2), p_fluk=round(fluk, 2), perangkat=nama)
    with db_lock:
        conn.execute("INSERT INTO readings VALUES (?,?,?,?,?,?,?,?,?)",
                     (now, nama, r.get("v"), r.get("i"), r.get("p"), r.get("e"),
                      r.get("f"), r.get("pf"), status))
        conn.commit()

# ---------------------------------------------------------------- sumber data
serial_port = None

def serial_loop(port, baud):
    global serial_port
    import serial
    while True:
        try:
            serial_port = serial.Serial(port, baud, timeout=2)
            print(f"[OK] Terhubung ke {port}")
            while True:
                line = serial_port.readline().decode(errors="ignore").strip()
                if not line.startswith("{"):
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if "error" in data:
                    latest.update(status="SENSOR TIDAK MERESPON", ts=time.time())
                elif "p" in data:
                    handle_reading(data)
                    # kirim status balik ke Arduino untuk ditampilkan di LCD (maks 16 karakter)
                    serial_port.write(f"S:{latest['status'][:16]}\n".encode())
        except Exception as ex:
            print(f"[!] Serial error: {ex}. Coba lagi 3 detik...")
            latest.update(status="ARDUINO TERPUTUS")
            time.sleep(3)

def demo_loop():
    """Simulasi laptop: aktif -> idle -> standby -> mati, berulang."""
    energy, t0 = 0.0, time.time()
    fases = [("aktif", 30), ("idle", 20), ("standby", 20), ("mati", 15)]
    while True:
        for fase, durasi in fases:
            for _ in range(durasi):
                base = {"aktif": 32, "idle": 9.5, "standby": 1.2, "mati": 0.0}[fase]
                noise = {"aktif": 5, "idle": 0.3, "standby": 0.1, "mati": 0}[fase]
                p = max(0.0, base + random.gauss(0, noise) +
                        (4 * math.sin(time.time() - t0) if fase == "aktif" else 0))
                v = 220 + random.gauss(0, 1.5)
                energy += p / 3600 / 1000
                handle_reading({"v": round(v, 1), "i": round(p / v / 0.9 if p else 0, 3),
                                "p": round(p, 1), "e": round(energy, 4),
                                "f": 50.0, "pf": 0.9 if p else 0})
                time.sleep(1)

# ---------------------------------------------------------------- web
app = Flask(__name__, static_folder=str(BASE / "static"))

@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")

@app.get("/api/latest")
def api_latest():
    return jsonify(latest)

@app.get("/api/history")
def api_history():
    menit = float(request.args.get("menit", 10))
    perangkat = request.args.get("perangkat")
    q = "SELECT ts,perangkat,v,i,p,e,status FROM readings WHERE ts>=?"
    args = [time.time() - menit * 60]
    if perangkat:
        q += " AND perangkat=?"; args.append(perangkat)
    q += " ORDER BY ts"
    with db_lock:
        rows = conn.execute(q, args).fetchall()
    # semua sampel dikirim (tanpa dikurangi): 1 baris = 1 sampel = 1 detik
    keys = ["ts", "perangkat", "v", "i", "p", "e", "status"]
    return jsonify([dict(zip(keys, r)) for r in rows])

@app.get("/api/summary")
def api_summary():
    """Energi & biaya per perangkat dan durasi tiap status (dari integrasi daya)."""
    menit = float(request.args.get("menit", 60 * 24))
    with db_lock:
        rows = conn.execute("SELECT ts,perangkat,p,status FROM readings WHERE ts>=? ORDER BY ts",
                            [time.time() - menit * 60]).fetchall()
    out, prev = {}, {}
    for ts, dev, p, st in rows:
        d = out.setdefault(dev, {"kwh": 0.0, "durasi_status": {}})
        if dev in prev:
            dt = ts - prev[dev]
            if 0 < dt < 10:                       # abaikan celah (alat dimatikan)
                d["kwh"] += (p or 0) * dt / 3.6e6
                d["durasi_status"][st] = d["durasi_status"].get(st, 0) + dt
        prev[dev] = ts
    for d in out.values():
        d["biaya_rp"] = round(d["kwh"] * config["tarif_per_kwh"], 2)
        d["kwh"] = round(d["kwh"], 5)
        d["durasi_status"] = {k: round(v) for k, v in d["durasi_status"].items()}
    return jsonify({"tarif_per_kwh": config["tarif_per_kwh"], "perangkat": out})

@app.get("/api/config")
def get_config():
    return jsonify(config)

@app.post("/api/perangkat")
def set_perangkat():
    nama = request.json.get("nama", "").strip().lower()
    if nama not in config["profil"]:
        config["profil"][nama] = dict(DEFAULT_CONFIG["profil"]["kipas"])
    config["perangkat_aktif"] = nama
    window.clear()
    CONFIG_PATH.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return jsonify(ok=True, perangkat=nama)

@app.post("/api/reset-energi")
def reset_energi():
    if serial_port:
        serial_port.write(b"RESET\n")
        return jsonify(ok=True)
    return jsonify(ok=False, pesan="Mode demo / Arduino tidak terhubung")

@app.get("/api/export.csv")
def export_csv():
    with db_lock:
        rows = conn.execute("SELECT * FROM readings ORDER BY ts").fetchall()
    lines = ["waktu,perangkat,tegangan_v,arus_a,daya_w,energi_kwh,frekuensi_hz,pf,status"]
    for r in rows:
        lines.append(",".join([time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r[0]))] +
                              ["" if x is None else str(x) for x in r[1:]]))
    return app.response_class("\n".join(lines), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=powertrace.csv"})

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", help="Port serial Arduino, mis. COM3 atau /dev/ttyACM0")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--demo", action="store_true", help="Data simulasi tanpa hardware")
    ap.add_argument("--web", type=int, default=8080, help="Port website (default 8080)")
    a = ap.parse_args()
    if a.demo:
        threading.Thread(target=demo_loop, daemon=True).start()
    elif a.port:
        threading.Thread(target=serial_loop, args=(a.port, a.baud), daemon=True).start()
    else:
        ap.error("isi --port COMx atau pakai --demo")
    print(f"Dashboard: http://localhost:{a.web}")
    app.run(host="127.0.0.1", port=a.web, debug=False)