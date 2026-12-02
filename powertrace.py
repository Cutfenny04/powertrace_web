"""
POWERTRACE - Server laptop (Python) - Kelompok 9, Teknik Komputer USK
=====================================================================
File ini hanya untuk MENJALANKAN program. Kodenya ada di folder server/:

  server/data_perangkat.py  data ambang daya & tarif PLN (dari sumber terverifikasi)
  server/pengaturan.py      baca/simpan config.json (profil perangkat)
  server/database.py        simpan & ambil data dari powertrace.db (SQLite)
  server/klasifikasi.py     menentukan MATI / STANDBY / IDLE / AKTIF
  server/sumber_data.py     baca Arduino lewat USB, atau data demo
  server/api.py             alamat-alamat website (Flask)

Tampilan website ada di folder static/ (index.html, css/, js/).

Install : pip install flask pyserial
Jalankan: python powertrace.py --port COM8      (Windows, dengan alat)
          python powertrace.py --demo           (tanpa alat)
Buka    : http://localhost:8080
Hosting : wsgi.py (di hosting) + jalankan_online.bat (di laptop), lihat README.md
"""
import argparse
import os
import threading

from server.api import app, atur_sandi
from server.sumber_data import serial_loop, demo_loop


def main():
    ap = argparse.ArgumentParser(description="Server POWERTRACE")
    ap.add_argument("--port", help="Port serial Arduino, mis. COM8 atau /dev/ttyACM0")
    ap.add_argument("--baud", type=int, default=9600)
    ap.add_argument("--demo", action="store_true", help="Data simulasi tanpa hardware")
    ap.add_argument("--web", type=int, default=8080, help="Port website (default 8080)")
    ap.add_argument("--host", default="127.0.0.1",
                    help="127.0.0.1 = hanya laptop ini (juga untuk Cloudflare Tunnel); 0.0.0.0 = bisa dibuka dari WiFi yang sama")
    ap.add_argument("--sandi", default=os.environ.get("POWERTRACE_SANDI"),
                    help="Kata sandi pengelola untuk tombol pengubah data (atau isi variabel POWERTRACE_SANDI)")
    a = ap.parse_args()
    atur_sandi(a.sandi)

    if a.demo:
        threading.Thread(target=demo_loop, daemon=True).start()
    elif a.port:
        threading.Thread(target=serial_loop, args=(a.port, a.baud), daemon=True).start()
    else:
        ap.error("isi --port COMx atau pakai --demo")

    print(f"Dashboard: http://localhost:{a.web}")
    print("Kata sandi pengelola: " + ("AKTIF" if a.sandi else "tidak dipakai (semua tombol bebas)"))
    app.run(host=a.host, port=a.web, debug=False)


if __name__ == "__main__":
    main()
