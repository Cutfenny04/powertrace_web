"""
data_uji.py — membaca data POWERTRACE untuk analisis (dipakai dua skrip lain)
-----------------------------------------------------------------------------
Sumber data yang bisa dipakai:
  - powertrace.csv  : hasil tombol "Unduh CSV" di website
  - powertrace.db   : database SQLite (mis. diunduh dari folder PythonAnywhere)

Penanda (opsional) dari website, disimpan sebagai JSON:
  buka  https://<akun>.pythonanywhere.com/api/penanda?menit=600&perangkat=<nama>
  lalu simpan halamannya sebagai penanda.json
"""
import csv
import json
import sqlite3
import time
from datetime import datetime
from pathlib import Path

LABEL = {"mati": "MATI", "standby": "STANDBY", "idle": "IDLE", "aktif": "AKTIF", "kosong": "KOSONG"}


def _angka(x):
    if x is None or x == "":
        return None
    try:
        return float(x)
    except ValueError:
        return None


def baca_data(path):
    """Kembalikan list dict: ts, perangkat, p, i, pf (angka ASLI sensor), status_web."""
    path = Path(path)
    rows = []
    if path.suffix.lower() == ".db":
        c = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        kolom = [r[1] for r in c.execute("PRAGMA table_info(readings)")]
        im = "i_mentah" if "i_mentah" in kolom else "i"
        pm = "pf_mentah" if "pf_mentah" in kolom else "pf"
        for ts, dev, p, i, pf, st in c.execute(
                f"SELECT ts,perangkat,COALESCE(p_mentah,p),{im},{pm},status FROM readings ORDER BY ts"):
            rows.append(dict(ts=ts, perangkat=dev, p=p, i=i, pf=pf, status_web=st))
        return rows
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("ts_unix"):
                ts = float(r["ts_unix"])
            else:   # CSV versi lama: waktu lokal laptop/server
                ts = time.mktime(time.strptime(r["waktu"], "%Y-%m-%d %H:%M:%S"))
            p = _angka(r.get("daya_mentah_sensor_w")) if r.get("daya_mentah_sensor_w") else _angka(r.get("daya_w"))
            i = _angka(r.get("arus_mentah_a")) if r.get("arus_mentah_a") else _angka(r.get("arus_a"))
            pf = _angka(r.get("pf_mentah")) if r.get("pf_mentah") else _angka(r.get("pf"))
            rows.append(dict(ts=ts, perangkat=r["perangkat"], p=p, i=i, pf=pf, status_web=r.get("status")))
    rows.sort(key=lambda r: r["ts"])
    return rows


def ke_ts(teks):
    """'2027-01-05 20:15:00' atau '20:15' (hari ini) -> detik unix (jam lokal)."""
    teks = teks.strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(teks, fmt).timestamp()
        except ValueError:
            pass
    jam = datetime.strptime(teks, "%H:%M:%S" if teks.count(":") == 2 else "%H:%M")
    return datetime.now().replace(hour=jam.hour, minute=jam.minute, second=jam.second,
                                  microsecond=0).timestamp()


def baca_label(path=None, penanda=None, perangkat=None):
    """Daftar segmen (mulai, selesai, perangkat, status_sebenarnya).
    label.csv  : kolom mulai,selesai,perangkat,status  (status: mati/standby/idle/aktif/kosong)
    penanda.json: teks penanda = nama status; segmen berlaku sampai penanda berikutnya."""
    seg = []
    if path:
        with open(path, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                seg.append((ke_ts(r["mulai"]), ke_ts(r["selesai"]), r["perangkat"].strip(),
                            LABEL[r["status"].strip().lower()]))
    if penanda:
        data = json.loads(Path(penanda).read_text(encoding="utf-8"))
        data = sorted(data, key=lambda d: d["ts"])
        for a, b in zip(data, data[1:] + [None]):
            kata = a["teks"].strip().lower().split()[0] if a["teks"].strip() else ""
            if kata not in LABEL:
                continue                     # penanda lain (mis. "kecepatan 2") dilewati
            akhir = b["ts"] if b else a["ts"] + 120
            # buang 10 detik pertama: jendela 3 sampel masih memuat kondisi sebelumnya
            seg.append((a["ts"] + 10, akhir, perangkat, LABEL[kata]))
    return seg
