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

# ---- penyaring noise PZEM saat stop kontak KOSONG
# Hasil ukur 29 Nov 2026 (tanpa beban apa pun): PZEM kadang membaca arus
# 0,020–0,031 A, daya 4,4–7 W, dengan PF 0,90–1,00, lalu kembali 0.
# Beban sungguhan yang dayanya sekecil itu (adaptor tanpa laptop, laptop sleep)
# justru ber-PF rendah: 0,09–0,77. Jadi "arus sangat kecil + PF hampir 1" = noise.
ARUS_MIN = 0.001          # A. Di bawah ini pasti dianggap 0
ARUS_NOISE = 0.035        # A. Arus maksimum yang masih mungkin noise
PF_NOISE = 0.90           # PF minimum ciri noise
serial_port = None        # diisi saat Arduino terhubung (dipakai api.py untuk RESET)


def buang_noise(data):
    """Jadikan 0 bila pembacaan cocok dengan ciri noise PZEM tanpa beban."""
    i, pf = data.get("i"), data.get("pf")
    data["p_mentah"] = data.get("p")      # angka asli PZEM (sama dengan di LCD)
    if i is None:
        return data
    # Catatan 2 Des 2026: di bawah sekitar 0,02 A PZEM membaca arus 0,000 A tapi
    # daya kadang 0,4–0,6 W, baik dengan HP tercolok maupun charger saja.
    # Angka itu di bawah batas ukur PZEM (tidak bisa dibedakan), jadi dianggap 0.
    if i < ARUS_MIN or (i <= ARUS_NOISE and pf is not None and pf >= PF_NOISE):
        if i > 0:   # tampilkan di terminal supaya bisa dicek apa yang dibuang
            print(f"[noise dibuang] i={i} A  p={data.get('p')} W  pf={pf}")
        data["p"], data["pf"], data["i"] = 0.0, 0.0, 0.0
    return data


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
                elif data.get("ulang"):
                    # Arduino masih hidup tapi PZEM belum punya angka baru: bukan hasil baca baru,
                    # tidak digambar di grafik
                    latest["ts"] = time.time()
                    serial_port.write(f"S:{latest['status'][:16]}\n".encode())
                elif "p" in data:
                    handle_reading(buang_noise(data))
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
