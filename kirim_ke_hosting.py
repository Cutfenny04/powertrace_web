"""
kirim_ke_hosting.py - dijalankan di LAPTOP yang tersambung ke Arduino
=====================================================================
Membaca data JSON dari Arduino lewat USB (sama seperti powertrace.py),
lalu mengirimnya ke web POWERTRACE yang sudah di-hosting.
Status dari hosting dikirim balik ke Arduino supaya LCD tetap menampilkan kondisi.

Kalau internet putus, data ditampung dulu (maks. 10 menit) lalu dikirim
sekaligus begitu tersambung lagi, jadi grafik di hosting tidak bolong.

Install : pip install pyserial          (tidak perlu Flask di laptop)
Jalankan: python kirim_ke_hosting.py --port COM7 --url https://namaakun.pythonanywhere.com --token KUNCI
          atau klik dua kali jalankan_online.bat
"""
import argparse
import json
import os
import time
import urllib.error
import urllib.request
from collections import deque


def kirim(url, token, sampel):
    req = urllib.request.Request(url.rstrip("/") + "/api/kirim",
                                 data=json.dumps({"sampel": sampel}).encode(),
                                 headers={"Content-Type": "application/json", "X-Token": token},
                                 method="POST")
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser(description="Kirim data POWERTRACE ke hosting")
    ap.add_argument("--port", required=True, help="Port Arduino, mis. COM7")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--url", default=os.environ.get("POWERTRACE_URL"), help="Alamat web hosting")
    ap.add_argument("--token", default=os.environ.get("POWERTRACE_TOKEN"), help="Kunci pengirim (sama dengan di hosting)")
    a = ap.parse_args()
    if not a.url or not a.token:
        ap.error("isi --url dan --token")

    import serial
    antre = deque(maxlen=600)            # tampungan saat internet putus (±10 menit)
    terakhir_kirim, gagal_beruntun = 0.0, 0

    while True:
        try:
            port = serial.Serial(a.port, a.baud, timeout=2)
            print(f"[OK] Terhubung ke Arduino di {a.port}. Mengirim ke {a.url}")
            while True:
                line = port.readline().decode(errors="ignore").strip()
                if line.startswith("{"):
                    try:
                        d = json.loads(line)
                    except json.JSONDecodeError:
                        d = None
                    if d and "p" in d and "error" not in d:
                        d["ts"] = time.time()
                        antre.append(d)
                # kirim tiap ±1 detik; saat gagal, coba lagi tiap 5 detik
                jeda = 1 if gagal_beruntun == 0 else 5
                if antre and time.time() - terakhir_kirim >= jeda:
                    terakhir_kirim = time.time()
                    paket = list(antre)
                    try:
                        jawab = kirim(a.url, a.token, paket)
                        for _ in paket:
                            antre.popleft()
                        if gagal_beruntun:
                            print(f"[OK] Tersambung lagi, {len(paket)} sampel tertunda terkirim")
                        gagal_beruntun = 0
                        if jawab.get("status"):
                            port.write(f"S:{jawab['status'][:16]}\n".encode())
                        for perintah in jawab.get("perintah", []):
                            port.write(f"{perintah}\n".encode())
                            print(f"[i] Perintah dari web: {perintah}")
                    except urllib.error.HTTPError as ex:
                        gagal_beruntun += 1
                        pesan = ex.read().decode(errors="ignore")[:120]
                        print(f"[!] Hosting menolak ({ex.code}): {pesan}")
                        if ex.code == 403:
                            print("    Cek --token: harus sama dengan POWERTRACE_TOKEN di hosting.")
                    except Exception as ex:
                        gagal_beruntun += 1
                        print(f"[!] Gagal kirim ({ex}). Data ditampung: {len(antre)} sampel")
        except Exception as ex:
            print(f"[!] Arduino: {ex}. Coba lagi 3 detik...")
            time.sleep(3)


if __name__ == "__main__":
    main()
