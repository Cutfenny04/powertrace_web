"""
analisis_derau.py — MENENTUKAN BATAS DERAU DARI STOPKONTAK KOSONG
-----------------------------------------------------------------
Langkah uji:
  1. Cabut semua beban dari stopkontak POWERTRACE (alat tetap menyala).
  2. Biarkan merekam 10–15 menit. Catat jam mulai dan selesai.
  3. Klik "Unduh CSV" di website, simpan sebagai powertrace.csv.
  4. Jalankan:
       python analisis/analisis_derau.py powertrace.csv --mulai "2027-01-05 20:00" --selesai "2027-01-05 20:15"

Hasil: ringkasan daya "hantu" yang terbaca PZEM tanpa beban, usulan batas_derau_w
untuk config.json, dan histogram derau_stopkontak_kosong.png (kalau matplotlib ada).
"""
import argparse
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from data_uji import baca_data, ke_ts  # noqa: E402


def persentil(xs, q):
    xs = sorted(xs)
    k = (len(xs) - 1) * q
    a, b = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[a] + (xs[b] - xs[a]) * (k - a)


def main():
    ap = argparse.ArgumentParser(description="Ukur derau PZEM saat stopkontak kosong")
    ap.add_argument("data", help="powertrace.csv (Unduh CSV) atau powertrace.db")
    ap.add_argument("--mulai", required=True, help='mis. "2027-01-05 20:00"')
    ap.add_argument("--selesai", required=True)
    ap.add_argument("--perangkat", help="nama profil yang dipilih saat uji (opsional)")
    a = ap.parse_args()

    t0, t1 = ke_ts(a.mulai), ke_ts(a.selesai)
    R = [r for r in baca_data(a.data) if t0 <= r["ts"] <= t1
         and (not a.perangkat or r["perangkat"] == a.perangkat)]
    if not R:
        sys.exit("Tidak ada data pada rentang waktu itu. Cek jam mulai/selesai dan nama perangkat.")

    p = [r["p"] or 0.0 for r in R]
    nol_arus = [r["p"] or 0.0 for r in R if (r["i"] or 0) < 0.001]
    ada_daya = [x for x in p if x > 0]
    durasi = (R[-1]["ts"] - R[0]["ts"]) / 60

    print(f"Pembacaan: {len(R)} dalam {durasi:.1f} menit")
    print(f"Daya 0 W      : {len(p) - len(ada_daya)} pembacaan ({100 * (len(p) - len(ada_daya)) / len(p):.1f}%)")
    print(f"Daya > 0 W    : {len(ada_daya)} pembacaan (derau)")
    if ada_daya:
        print(f"  median {statistics.median(ada_daya):.2f} W | persentil 99 {persentil(ada_daya, .99):.2f} W"
              f" | maksimum {max(ada_daya):.2f} W")
    if nol_arus:
        maks0 = max(nol_arus)
        usul = round(maks0 + 0.1, 1)
        print(f"Saat arus terbaca 0,000 A: daya maksimum {maks0:.2f} W")
        print(f"\nUsulan config.json ->  \"batas_derau_w\": {usul}")
        print("(maksimum derau saat arus 0 A + 0,1 W, yaitu satu langkah resolusi daya PZEM)")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6, 3.5))
        ax.hist(p, bins=[x / 10 for x in range(0, int(max(p) * 10) + 3)], color="#2f6f4e")
        ax.set_xlabel("Daya terbaca PZEM-004T (W)")
        ax.set_ylabel("Jumlah pembacaan")
        ax.set_title("Derau saat stopkontak kosong")
        fig.tight_layout()
        fig.savefig("derau_stopkontak_kosong.png", dpi=200)
        print("Grafik: derau_stopkontak_kosong.png")
    except ImportError:
        print("(pip install matplotlib untuk membuat grafik)")


if __name__ == "__main__":
    main()
