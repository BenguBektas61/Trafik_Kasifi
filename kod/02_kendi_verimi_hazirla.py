# Tekrar çalıştırma koruması
TEKRAR_CALISTIRMAYA_IZIN = False
if not TEKRAR_CALISTIRMAYA_IZIN:
    raise SystemExit("Bu kod veri hazırlığında bir kez çalıştırıldı, tekrar çalıştırılırsa veri bozulur. Bkz. README.")

# Tekrar çalıştırma: alt klasörlerdeki kırpılmış resimleri de girdi sanar.
import csv
import zipfile
from pathlib import Path

import cv2
from PIL import Image, ImageDraw, ImageFont, ImageOps

# HEIC desteği için pillow-heif kuruluysa kullan (iphone için)
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
except ImportError:
    pass

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
veri_klasoru = proje_klasoru / "veri" / "1_ham" / "telefon"
acilan_klasor = veri_klasoru
kareler_klasoru = proje_klasoru / "veri" / "ara" / "kareler"
onizleme_klasoru = proje_klasoru / "veri" / "ara" / "onizleme"
kaynak_csv_yolu = proje_klasoru / "veri" / "1_ham" / "kararlar" / "kaynak.csv"

fotograf_uzantilari = {".jpg", ".jpeg", ".png", ".heic"}
video_uzantilari = {".mp4", ".mov"}
saniyedeki_kare_sayisi = 2
onizleme_baslangic_resim_sayisi = 20

# Zip dosyalarını acilan klasörüne aç (ham dosyalara dokunmadan)
for zip_yolu in sorted(veri_klasoru.glob("*.zip")):
    with zipfile.ZipFile(zip_yolu) as zip_arsivi:
        zip_arsivi.extractall(acilan_klasor / zip_yolu.stem)

# Girdi dosyalarını topla: kareler ve onizleme çıktı klasörleri girdi sayılmaz,
# adında "kirpilmis" geçenler atlanır
girdi_dosyalari = []
for dosya_yolu in sorted(veri_klasoru.rglob("*")):
    if not dosya_yolu.is_file():
        continue
    if kareler_klasoru in dosya_yolu.parents or onizleme_klasoru in dosya_yolu.parents:
        continue
    if dosya_yolu.suffix.lower() not in fotograf_uzantilari | video_uzantilari:
        continue
    if "kirpilmis" in dosya_yolu.name.lower():
        continue
    girdi_dosyalari.append(dosya_yolu)

# Önceki çalıştırmanın çıktılarını temizle (yalnızca bu kodun ürettiği kareler ve önizlemeler)
for cikti_klasoru in (kareler_klasoru, onizleme_klasoru):
    cikti_klasoru.mkdir(exist_ok=True)
    for eski_dosya in cikti_klasoru.glob("*.jpg"):
        eski_dosya.unlink()

kaynak_satirlari = []

# Her dosyadan kareleri çıkar: fotoğraf tek kare, video saniyede 2 kare
for dosya_numarasi, dosya_yolu in enumerate(girdi_dosyalari, start=1):
    kaynak_adi = str(dosya_yolu.relative_to(veri_klasoru)).replace("\\", "/")

    if dosya_yolu.suffix.lower() in fotograf_uzantilari:
        # Fotoğraf: EXIF yönüne göre döndür, RGB'ye çevir, jpg kaydet
        resim = Image.open(dosya_yolu)
        resim = ImageOps.exif_transpose(resim).convert("RGB")
        kare_adi = f"dosya{dosya_numarasi:03d}_kare01.jpg"
        resim.save(kareler_klasoru / kare_adi, quality=95)
        kaynak_satirlari.append([kare_adi, kaynak_adi])
    else:
        # Video: OpenCV yönü kendisi düzeltir; her 0.5 saniyede bir kare al
        video = cv2.VideoCapture(str(dosya_yolu))
        saniyedeki_kare = video.get(cv2.CAP_PROP_FPS) or 30
        sonraki_alinacak_kare = 0.0
        okunan_kare_sirasi = 0
        kare_numarasi = 0
        while True:
            okundu, kare = video.read()
            if not okundu:
                break
            if okunan_kare_sirasi >= sonraki_alinacak_kare:
                kare_numarasi += 1
                kare_adi = f"dosya{dosya_numarasi:03d}_kare{kare_numarasi:02d}.jpg"
                cv2.imwrite(str(kareler_klasoru / kare_adi), kare, [cv2.IMWRITE_JPEG_QUALITY, 95])
                kaynak_satirlari.append([kare_adi, kaynak_adi])
                sonraki_alinacak_kare += saniyedeki_kare / saniyedeki_kare_sayisi
            okunan_kare_sirasi += 1
        video.release()

# Hangi kare hangi dosyadan geldi: kaynak.csv
with open(kaynak_csv_yolu, "w", newline="", encoding="utf-8-sig") as kaynak_dosyasi:
    yazici = csv.writer(kaynak_dosyasi)
    yazici.writerow(["kare_adi", "kaynak_dosya"])
    yazici.writerows(kaynak_satirlari)

# Önizleme tabloları: 20'şerli, adları resmin altında
kare_adlari = [satir[0] for satir in kaynak_satirlari]
sutun_sayisi = 5
kucuk_resim_boyutu = (320, 320)
yazi_yuksekligi = 28
yazi_tipi = ImageFont.load_default(size=18)

for tablo_numarasi, baslangic in enumerate(range(0, len(kare_adlari), onizleme_baslangic_resim_sayisi), start=1):
    tablo_kareleri = kare_adlari[baslangic:baslangic + onizleme_baslangic_resim_sayisi]
    satir_sayisi = -(-len(tablo_kareleri) // sutun_sayisi)
    hucre_genisligi = kucuk_resim_boyutu[0]
    hucre_yuksekligi = kucuk_resim_boyutu[1] + yazi_yuksekligi
    tablo = Image.new("RGB", (sutun_sayisi * hucre_genisligi, satir_sayisi * hucre_yuksekligi), "white")
    cizim = ImageDraw.Draw(tablo)
    for sira, kare_adi in enumerate(tablo_kareleri):
        kucuk_resim = Image.open(kareler_klasoru / kare_adi).convert("RGB")
        kucuk_resim.thumbnail(kucuk_resim_boyutu)
        x_konumu = (sira % sutun_sayisi) * hucre_genisligi
        y_konumu = (sira // sutun_sayisi) * hucre_yuksekligi
        tablo.paste(kucuk_resim, (x_konumu, y_konumu))
        cizim.text((x_konumu + 4, y_konumu + kucuk_resim_boyutu[1] + 4), kare_adi, fill="black", font=yazi_tipi)
    tablo.save(onizleme_klasoru / f"onizleme_{tablo_numarasi:02d}.jpg", quality=90)

# Özet
print(f"Girdi dosyası: {len(girdi_dosyalari)}, çıkan kare: {len(kare_adlari)}, önizleme tablosu: {tablo_numarasi}")
