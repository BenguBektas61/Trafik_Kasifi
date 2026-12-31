import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
veri_klasoru = proje_klasoru / "veri" / "1_ham"
eski_internet_klasoru = veri_klasoru / "wikimedia_kucuk"  # yalnızca 24_durak için
buyuk_klasor = veri_klasoru / "wikimedia"
levhalar_klasoru = proje_klasoru / "veri" / "2_temiz" / "internet"
kontrol_klasoru = proje_klasoru / "veri" / "kontrol_gorselleri" / "internet_kontrol"

kenar_boslugu_orani = 1.2  # levhanın etrafında yaklaşık %10'ar boşluk

# Karar dosyasını oku
with open(buyuk_klasor / "internet_oneri.csv", encoding="utf-8-sig") as oneri_dosyasi:
    satirlar = list(csv.DictReader(oneri_dosyasi))

# Önceki çalıştırmanın çıktılarını temizle (yalnızca bu kodun ürettiği jpg, png ve csv dosyaları)
for cikti_klasoru in (levhalar_klasoru, kontrol_klasoru):
    cikti_klasoru.mkdir(exist_ok=True)
    for eski_dosya in cikti_klasoru.rglob("*"):
        if eski_dosya.suffix in (".jpg", ".png", ".csv"):
            eski_dosya.unlink()
    for eski_klasor in sorted(cikti_klasoru.glob("*"), reverse=True):
        if eski_klasor.is_dir() and not any(eski_klasor.iterdir()):
            eski_klasor.rmdir()

kirpma_sayaclari = {}
kaynak_satirlari = []

# "al" yazan her levhayı kare (1:1) olarak kırp
for satir in satirlar:
    if satir["karar"] != "al" or satir["genislik"] == "":
        continue

    # Resmi RGB olarak aç (saydam png/webp ise beyaz zemine koy)
    kaynak_klasoru = eski_internet_klasoru if satir["kaynak_klasor"] == "eski" else buyuk_klasor
    resim = Image.open(kaynak_klasoru / satir["klasor"] / satir["dosya_adi"]).convert("RGBA")
    beyaz_zemin = Image.new("RGBA", resim.size, (255, 255, 255, 255))
    beyaz_zemin.alpha_composite(resim)
    resim = beyaz_zemin.convert("RGB")
    resim_genisligi, resim_yuksekligi = resim.size

    sol = int(satir["sol"])
    ust = int(satir["ust"])
    sag = sol + int(satir["genislik"])
    alt = ust + int(satir["yukseklik"])

    # Kare kenarı: levhanın uzun kenarı + boşluk; resmi aşmasın
    kenar = min(max(sag - sol, alt - ust) * kenar_boslugu_orani, resim_genisligi, resim_yuksekligi)
    # Kareyi levhanın ortasına koy, resmin dışına taşıyorsa kaydır
    kirpma_solu = min(max((sol + sag) / 2 - kenar / 2, 0), resim_genisligi - kenar)
    kirpma_ustu = min(max((ust + alt) / 2 - kenar / 2, 0), resim_yuksekligi - kenar)
    # Altta istenmeyen bir yazı varsa (alt_sinir), kareyi yukarı kaydır
    if satir["alt_sinir"] != "" and kirpma_ustu + kenar > int(satir["alt_sinir"]):
        kirpma_ustu = max(int(satir["alt_sinir"]) - kenar, 0)
    kirpilmis_resim = resim.crop((round(kirpma_solu), round(kirpma_ustu), round(kirpma_solu + kenar), round(kirpma_ustu + kenar)))

    # Kaydet: internet_levhalar/<levha adı>/net_001.jpg
    levha_klasoru = levhalar_klasoru / satir["klasor"]
    levha_klasoru.mkdir(exist_ok=True)
    kirpma_sayaclari[satir["klasor"]] = kirpma_sayaclari.get(satir["klasor"], 0) + 1
    yeni_ad = f"net_{kirpma_sayaclari[satir['klasor']]:03d}.jpg"
    kirpilmis_resim.save(levha_klasoru / yeni_ad, quality=95)
    kaynak_satirlari.append([satir["klasor"], yeni_ad, satir["dosya_adi"]])

# Hangi ad hangi dosyadan geldi
with open(levhalar_klasoru / "internet_kaynak.csv", "w", newline="", encoding="utf-8-sig") as kaynak_dosyasi:
    yazici = csv.writer(kaynak_dosyasi)
    yazici.writerow(["klasor", "kirpilmis_ad", "kaynak_dosya"])
    yazici.writerows(kaynak_satirlari)

# Kontrol görselleri: her levha için kırpmalar, altında adlarıyla
yazi_tipi = ImageFont.load_default(size=14)
hucre_boyutu = 240
yazi_yuksekligi = 40
sutun_sayisi = 6
for levha_klasoru in sorted(levhalar_klasoru.iterdir()):
    if not levha_klasoru.is_dir():
        continue
    dosyalar = sorted(levha_klasoru.glob("*.jpg"))
    satir_sayisi = -(-len(dosyalar) // sutun_sayisi)
    tablo = Image.new("RGB", (sutun_sayisi * hucre_boyutu, satir_sayisi * (hucre_boyutu + yazi_yuksekligi)), "white")
    cizim = ImageDraw.Draw(tablo)
    for sira, dosya in enumerate(dosyalar):
        kucuk_resim = Image.open(dosya).convert("RGB")
        # Küçük kırpmaları da hücreyi dolduracak kadar büyüt (oranı bozmadan)
        kucuk_resim = kucuk_resim.resize((hucre_boyutu - 6, hucre_boyutu - 6), Image.LANCZOS)
        x_konumu = (sira % sutun_sayisi) * hucre_boyutu
        y_konumu = (sira // sutun_sayisi) * (hucre_boyutu + yazi_yuksekligi)
        tablo.paste(kucuk_resim, (x_konumu + 3, y_konumu + 3))
        kaynak_adi = [satir[2] for satir in kaynak_satirlari if satir[0] == levha_klasoru.name and satir[1] == dosya.name][0]
        cizim.text((x_konumu + 3, y_konumu + hucre_boyutu), dosya.name, fill="black", font=yazi_tipi)
        cizim.text((x_konumu + 3, y_konumu + hucre_boyutu + 16), kaynak_adi[:30], fill="black", font=yazi_tipi)
    tablo.save(kontrol_klasoru / f"{levha_klasoru.name}.png")

# Özet tablo: levha, aday, alınan, silinen (aday = fotoğraf sayısı, alınan = kırpılan levha sayısı)
print(f"{'levha':<16}{'aday':>6}{'alınan':>8}{'silinen':>9}")
toplamlar = [0, 0, 0]
for klasor_adi in ["01_dur", "09_yaya_gecidi", "23_park_yasak", "24_durak", "25_park_yeri"]:
    klasor_satirlari = [s for s in satirlar if s["klasor"] == klasor_adi]
    aday_dosyalar = {s["dosya_adi"] for s in klasor_satirlari}
    alinan_dosyalar = {s["dosya_adi"] for s in klasor_satirlari if s["karar"] == "al"}
    sayilar = [len(aday_dosyalar), kirpma_sayaclari.get(klasor_adi, 0), len(aday_dosyalar - alinan_dosyalar)]
    print(f"{klasor_adi:<16}{sayilar[0]:>6}{sayilar[1]:>8}{sayilar[2]:>9}")
    toplamlar = [a + b for a, b in zip(toplamlar, sayilar)]
print(f"{'TOPLAM':<16}{toplamlar[0]:>6}{toplamlar[1]:>8}{toplamlar[2]:>9}")
