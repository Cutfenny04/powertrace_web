"""
database.py — PENYIMPANAN DATA (SQLite, file powertrace.db)
-----------------------------------------------------------
Satu tabel `readings`: satu baris = satu sampel PZEM (±1 detik).
"""
import sqlite3
import threading
import time

from .pengaturan import BASE

DB_PATH = BASE / "powertrace.db"
db_lock = threading.Lock()


def _buka():
    c = sqlite3.connect(DB_PATH, check_same_thread=False)
    c.execute("""CREATE TABLE IF NOT EXISTS readings(
        ts REAL, perangkat TEXT, v REAL, i REAL, p REAL, e REAL, f REAL, pf REAL, status TEXT)""")
    c.execute("CREATE INDEX IF NOT EXISTS idx_ts ON readings(ts)")
    c.execute("UPDATE readings SET status='AKTIF' WHERE status='HIDUP'")   # data versi lama
    c.commit()
    return c


conn = _buka()


def simpan(ts, perangkat, r, status):
    with db_lock:
        conn.execute("INSERT INTO readings VALUES (?,?,?,?,?,?,?,?,?)",
                     (ts, perangkat, r.get("v"), r.get("i"), r.get("p"),
                      r.get("e"), r.get("f"), r.get("pf"), status))
        conn.commit()


def riwayat(menit, perangkat=None):
    """Semua sampel dalam `menit` terakhir (tidak dikurangi), untuk grafik."""
    q = "SELECT ts,v,i,p,e,status FROM readings WHERE ts>=?"
    args = [time.time() - menit * 60]
    if perangkat:
        q += " AND perangkat=?"
        args.append(perangkat)
    with db_lock:
        rows = conn.execute(q + " ORDER BY ts", args).fetchall()
    keys = ["ts", "v", "i", "p", "e", "status"]
    return [dict(zip(keys, r)) for r in rows]


def ringkasan(menit, tarif_kwh):
    """Energi (kWh), biaya, dan lama tiap kondisi per perangkat."""
    with db_lock:
        rows = conn.execute("SELECT ts,perangkat,p,status FROM readings WHERE ts>=? ORDER BY ts",
                            [time.time() - menit * 60]).fetchall()
    out, ts_lalu = {}, {}
    for ts, dev, p, st in rows:
        d = out.setdefault(dev, {"kwh": 0.0, "durasi_status": {}})
        if dev in ts_lalu and 0 < ts - ts_lalu[dev] < 10:      # lewati jeda > 10 dtk (alat mati)
            dt = ts - ts_lalu[dev]
            d["kwh"] += (p or 0) * dt / 3.6e6                   # W·detik -> kWh
            d["durasi_status"][st] = d["durasi_status"].get(st, 0) + dt
        ts_lalu[dev] = ts
    for d in out.values():
        d["biaya_rp"] = round(d["kwh"] * tarif_kwh, 2)
        d["kwh"] = round(d["kwh"], 6)
        d["durasi_status"] = {k: round(v) for k, v in d["durasi_status"].items()}
    return out


def semua_csv():
    with db_lock:
        rows = conn.execute("SELECT * FROM readings ORDER BY ts").fetchall()
    lines = ["waktu,perangkat,tegangan_v,arus_a,daya_w,energi_kwh,frekuensi_hz,pf,status"]
    for r in rows:
        waktu = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r[0]))
        lines.append(",".join([waktu] + ["" if x is None else str(x) for x in r[1:]]))
    return "\n".join(lines)
