"""
klasifikasi.py — MENENTUKAN KONDISI PERANGKAT
---------------------------------------------
Setiap sampel baru masuk ke `jendela` (sampel beberapa detik terakhir).
Dari jendela itu dihitung:
  level = median_low daya  -> tidak terseret lonjakan sesaat
  fluk  = median selisih antar-sampel -> tinggi saat perangkat dipakai
Lalu dibandingkan dengan ambang profil perangkat:
  level < mati                     -> MATI
  level < standby                  -> STANDBY
  level < idle dan fluk kecil      -> IDLE
  selain itu                       -> AKTIF
"""
import statistics
import time
from collections import deque

from . import database
from .pengaturan import config, cfg_lock

jendela = deque()
# data terakhir yang dibaca website lewat /api/latest
latest = {"status": "MENUNGGU DATA", "ts": None, "sumber": "-"}


def classify(samples, prof):
    powers = [s["p"] for s in samples if s.get("p") is not None]
    if not powers:
        return "TIDAK ADA DATA", 0.0, 0.0
    level = statistics.median_low(powers)
    diffs = [abs(b - a) for a, b in zip(powers, powers[1:])]
    fluk = statistics.median(diffs) if diffs else 0.0

    if level < prof["mati"]:
        status = "MATI"
    elif level < prof["standby"]:
        status = "STANDBY"
    elif level < prof["idle"] and fluk < 0.15 * max(level, 1):
        status = "IDLE"
    else:
        status = "AKTIF"
    return status, level, fluk


def handle_reading(r):
    """Dipanggil sumber_data.py tiap ada sampel baru (dict v, i, p, e, f, pf)."""
    now = time.time()
    r["ts"] = now
    with cfg_lock:
        nama = config["perangkat_aktif"]
        prof = dict(config["profil"][nama])
        lebar = config["window_detik"]

    jendela.append(r)
    while jendela and now - jendela[0]["ts"] > lebar:
        jendela.popleft()

    status, level, fluk = classify(list(jendela), prof)
    latest.update(r, status=status, p_level=round(level, 2), p_fluk=round(fluk, 2), perangkat=nama)
    database.simpan(now, nama, r, status)
