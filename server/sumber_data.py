"""
sumber_data.py — DARI MANA DATA DATANG
--------------------------------------
serial_loop : baca JSON dari Arduino lewat USB, mis. {"v":220.1,"i":0.12,"p":20.3,...}
              lalu kirim balik "S:<STATUS>" supaya LCD menampilkan kondisi.
demo_loop   : data simulasi (tanpa alat) yang polanya mengikuti jenis perangkat aktif.
Keduanya berjalan di thread terpisah dan memanggil klasifikasi.handle_reading().
"""
import json
import math
import random
import time

from .data_perangkat import PRESETS
from .klasifikasi import handle_reading, latest
from .pengaturan import config, cfg_lock

ARUS_MIN = 0.001          # A. Di bawah ini daya dianggap 0 (noise PZEM tanpa beban)
serial_port = None        # diisi saat Arduino terhubung (dipakai api.py untuk RESET)


def serial_loop(port, baud):
    global serial_port
    import serial                       # pyserial
    while True:
        try:
            serial_port = serial.Serial(port, baud, timeout=2)
            latest["sumber"] = f"Arduino {port}"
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
                    if data.get("i") is not None and data["i"] < ARUS_MIN:
                        data["p"], data["pf"] = 0.0, 0.0
                    handle_reading(data)
                    serial_port.write(f"S:{latest['status'][:16]}\n".encode())
        except Exception as ex:
            serial_port = None
            print(f"[!] Serial error: {ex}. Coba lagi 3 detik...")
            latest.update(status="ARDUINO TERPUTUS", sumber=f"Arduino {port} (terputus)")
            time.sleep(3)


def _jenis_aktif():
    with cfg_lock:
        return config["profil"][config["perangkat_aktif"]]["jenis"]


def demo_loop():
    energi, t0 = 0.0, time.time()
    latest["sumber"] = "Mode demo (data simulasi)"
    while True:
        jenis = _jenis_aktif()
        # pola demo: daftar (kondisi, durasi detik, daya dasar W, noise W)
        for _, durasi, base, noise in PRESETS[jenis]["demo"]:
            for _ in range(durasi):
                if _jenis_aktif() != jenis:          # perangkat diganti -> ulang pola baru
                    break
                goyang = 0.12 * base * math.sin(time.time() - t0) if noise > 0.1 * base else 0
                p = max(0.0, base + random.gauss(0, noise) + goyang)
                v = 220 + random.gauss(0, 1.2)
                energi += p / 3.6e6
                handle_reading({"v": round(v, 1), "i": round(p / v / 0.9, 3) if p else 0.0,
                                "p": round(p, 1), "e": round(energi, 4), "f": 50.0,
                                "pf": 0.9 if p else 0})
                time.sleep(1)
            else:
                continue
            break
