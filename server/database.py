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
    kolom = [r[1] for r in c.execute("PRAGMA table_info(readings)")]
    if "p_mentah" not in kolom:         # database versi lama: tambah kolom daya mentah
        c.execute("ALTER TABLE readings ADD COLUMN p_mentah REAL")
    for k in ("i_mentah", "pf_mentah"):  # arus & PF asli sebelum penyaring derau
        if k not in kolom:
            c.execute(f"ALTER TABLE readings ADD COLUMN {k} REAL")
    c.execute("UPDATE readings SET status='AKTIF' WHERE status='HIDUP'")   # data versi lama
    # penanda kejadian yang diketik di grafik, mis. "kecepatan 2"
    c.execute("""CREATE TABLE IF NOT EXISTS penanda(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, perangkat TEXT, teks TEXT)""")
    c.commit()
    return c


conn = _buka()


def simpan(ts, perangkat, r, status):
    with db_lock:
        conn.execute("INSERT INTO readings (ts,perangkat,v,i,p,e,f,pf,status,p_mentah,i_mentah,pf_mentah) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                     (ts, perangkat, r.get("v"), r.get("i"), r.get("p"),
                      r.get("e"), r.get("f"), r.get("pf"), status,
                      r.get("p_mentah", r.get("p")), r.get("i_mentah", r.get("i")),
                      r.get("pf_mentah", r.get("pf"))))
        conn.commit()


def riwayat(menit, perangkat=None, terakhir=False, sejak=None):
    """Semua sampel dalam `menit` terakhir (tidak dikurangi), untuk grafik.
    terakhir=True: `menit` terakhir dihitung dari sampel terakhir perangkat itu
    (dipakai fitur Bandingkan, karena perangkat lain diukur di waktu lain).
    sejak=ts: hanya sampel yang lebih baru dari ts (grafik menambah titik baru saja)."""
    akhir = time.time()
    if terakhir and perangkat:
        with db_lock:
            row = conn.execute("SELECT MAX(ts) FROM readings WHERE perangkat=?", [perangkat]).fetchone()
        if not row or row[0] is None:
            return []
        akhir = row[0]
    q = "SELECT ts,v,i,p,e,status,p_mentah FROM readings WHERE ts>=?"
    args = [akhir - menit * 60]
    if terakhir:                         # batas atas hanya untuk Bandingkan
        q += " AND ts<=?"
        args.append(akhir + 1)
    if sejak is not None:
        q += " AND ts>?"
        args.append(sejak)
    if perangkat:
        q += " AND perangkat=?"
        args.append(perangkat)
    with db_lock:
        rows = conn.execute(q + " ORDER BY ts", args).fetchall()
    keys = ["ts", "v", "i", "p", "e", "status", "p_mentah"]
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
        rows = conn.execute("SELECT ts,perangkat,v,i,p,e,f,pf,status,p_mentah,i_mentah,pf_mentah,ts "
                            "FROM readings ORDER BY ts").fetchall()
    lines = ["waktu,perangkat,tegangan_v,arus_a,daya_w,energi_kwh,frekuensi_hz,pf,status,"
             "daya_mentah_sensor_w,arus_mentah_a,pf_mentah,ts_unix"]
    for r in rows:
        waktu = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r[0]))
        lines.append(",".join([waktu] + ["" if x is None else str(x) for x in r[1:]]))
    return "\n".join(lines)


# ------------------------------------------------------------ penanda kejadian
def tambah_penanda(ts, perangkat, teks):
    with db_lock:
        cur = conn.execute("INSERT INTO penanda(ts,perangkat,teks) VALUES (?,?,?)", (ts, perangkat, teks))
        conn.commit()
        return cur.lastrowid


def daftar_penanda(menit, perangkat):
    with db_lock:
        rows = conn.execute("SELECT id,ts,teks FROM penanda WHERE perangkat=? AND ts>=? ORDER BY ts",
                            [perangkat, time.time() - menit * 60]).fetchall()
    return [{"id": r[0], "ts": r[1], "teks": r[2]} for r in rows]


def hapus_penanda(pid):
    with db_lock:
        n = conn.execute("DELETE FROM penanda WHERE id=?", [pid]).rowcount
        conn.commit()
    return n > 0
