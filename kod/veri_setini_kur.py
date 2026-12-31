import subprocess
import sys
from pathlib import Path

# Veri setini kuran kodlar (bu sırayla çalışmalı)
kod_klasoru = Path(__file__).resolve().parent
kod_adlari = [
    "07_egitim_test_ayir.py",
    "08_gtsrb_ayir.py",
    "09_diger_hazirla.py",
    "10_turk_cogalt.py",
]

# Kodları sırayla çalıştır, biri hata verirse dur
for kod_adi in kod_adlari:
    print(f"\n=== {kod_adi} ===", flush=True)
    sonuc = subprocess.run([sys.executable, str(kod_klasoru / kod_adi)])
    if sonuc.returncode != 0:
        raise SystemExit(f"HATA: {kod_adi} hata verdi, işlem durduruldu.")

print("\nVeri seti hazır.")
