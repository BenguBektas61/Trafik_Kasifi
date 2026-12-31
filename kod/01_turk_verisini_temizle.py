# Tekrar çalıştırma koruması
TEKRAR_CALISTIRMAYA_IZIN = False
if not TEKRAR_CALISTIRMAYA_IZIN:
    raise SystemExit("Bu kod veri hazırlığında bir kez çalıştırıldı, tekrar çalıştırılırsa veri bozulur. Bkz. README.")

import shutil
import zipfile
from pathlib import Path

# 25 levhanın listesi: klasör adı -> sınıf numarası
levhalar = {
    "01_dur": 11,
    "02_yol_ver": 77,
    "03_girisi_olmayan_yol": 13,
    "04_tasit_trafigine_kapali": 14,
    "05_gecmek_yasak": 10,
    "06_soldan_gidiniz": 43,
    "07_hiz_30": 1,
    "08_hiz_50": 3,
    "09_yaya_gecidi": 4,
    "10_okul_gecidi": 21,
    "11_isikli_isaret": 49,
    "12_yol_calismasi": 48,
    "13_dikkat": 67,
    "14_kasisli_yol": 60,
    "15_kaygan_yol": 61,
    "16_sola_viraj": 5,
    "17_saga_viraj": 50,
    "18_ileri_mecburi": 36,
    "19_ileriden_saga": 40,
    "20_ileriden_sola": 41,
    "21_sagdan_gidiniz": 42,
    "22_ada_etrafindan": 44,
    "23_park_yasak": 81,
    "24_durak": 80,
    "25_park_yeri": 83,
}

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
zip_dosyasi = proje_klasoru / "veri" / "1_ham" / "archive.zip"
ham_klasor = proje_klasoru / "veri" / "1_ham" / "turk_tamami"
temiz_klasor = proje_klasoru / "veri" / "2_temiz" / "turk"

# Zip dosyasını ham klasörüne aç (ham klasörde zaten varsa tekrar açma)
if not (ham_klasor / "Trafik" / "Trafik").exists():
    with zipfile.ZipFile(zip_dosyasi) as zip_arsivi:
        zip_arsivi.extractall(ham_klasor)

siniflar_klasoru = ham_klasor / "Trafik" / "Trafik"

# Tablo başlığı
print(f"{'Levha':<28}{'Toplam':>8}{'Atılan':>8}{'Kalan':>8}")
print("-" * 52)

genel_toplam = 0
genel_atilan = 0
genel_kalan = 0

# Her levha için: aug ile başlayanları atla, kalanları temiz klasöre kopyala
for klasor_adi, sinif_no in levhalar.items():
    kaynak_klasor = siniflar_klasoru / str(sinif_no)
    hedef_klasor = temiz_klasor / klasor_adi
    hedef_klasor.mkdir(parents=True, exist_ok=True)

    toplam_sayisi = 0
    atilan_sayisi = 0
    kalan_sayisi = 0

    for dosya_yolu in sorted(kaynak_klasor.iterdir()):
        if not dosya_yolu.is_file():
            continue
        toplam_sayisi += 1

        # Adı "aug" ile başlayan dosyaları atla
        if dosya_yolu.name.startswith("aug"):
            atilan_sayisi += 1
            continue

        # Dosyayı adını değiştirmeden kopyala
        shutil.copy2(dosya_yolu, hedef_klasor / dosya_yolu.name)
        kalan_sayisi += 1

    print(f"{klasor_adi:<28}{toplam_sayisi:>8}{atilan_sayisi:>8}{kalan_sayisi:>8}")

    genel_toplam += toplam_sayisi
    genel_atilan += atilan_sayisi
    genel_kalan += kalan_sayisi

# Genel toplam satırı
print("-" * 52)
print(f"{'GENEL TOPLAM':<28}{genel_toplam:>8}{genel_atilan:>8}{genel_kalan:>8}")
