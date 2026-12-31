import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Seçilecek levhalar (klasör adı: GTSRB sınıf numarası)
levha_siniflari = {
    "01_dur": 14, "02_yol_ver": 13, "03_girisi_olmayan_yol": 17, "04_tasit_trafigine_kapali": 15,
    "05_gecmek_yasak": 9, "06_soldan_gidiniz": 39, "07_hiz_30": 1, "08_hiz_50": 2,
    "09_yaya_gecidi": 27, "10_okul_gecidi": 28, "11_isikli_isaret": 26, "12_yol_calismasi": 25,
    "13_dikkat": 18, "14_kasisli_yol": 22, "15_kaygan_yol": 23, "16_sola_viraj": 19,
    "17_saga_viraj": 20, "18_ileri_mecburi": 35, "19_ileriden_saga": 33, "20_ileriden_sola": 34,
    "21_sagdan_gidiniz": 38, "22_ada_etrafindan": 40,
}

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
zip_yolu = proje_klasoru / "veri" / "1_ham" / "gtsrb.zip"
ham_klasoru = proje_klasoru / "veri" / "1_ham" / "gtsrb_acilmis"
secilen_klasoru = proje_klasoru / "veri" / "2_temiz" / "gtsrb"
kontrol_yolu = proje_klasoru / "veri" / "kontrol_gorselleri" / "gtsrb_kontrol.png"

# Zip'in yapısını tanı ve yalnızca eğitim klasörünü aç (açılmış dosyalar tekrar açılmaz)
with zipfile.ZipFile(zip_yolu) as zip_arsivi:
    zip_adlari = zip_arsivi.namelist()
    if any(ad.startswith("Train/14/") for ad in zip_adlari):
        egitim_on_eki, uzanti, levha_sirasi = "Train/", ".png", 1  # 00014_00001_00029: ortadaki sayı
    elif any(ad.startswith("Final_Training/Images/00014/") for ad in zip_adlari):
        egitim_on_eki, uzanti, levha_sirasi = "Final_Training/Images/", ".ppm", 0  # 00001_00029: ilk sayı
    else:
        raise SystemExit("DURDUM: zip içinde beklenen klasör yapısı yok")

    egitim_dosyalari = [ad for ad in zip_adlari if ad.startswith(egitim_on_eki) and ad.endswith(uzanti)]
    acilmamis_dosyalar = [ad for ad in egitim_dosyalari if not (ham_klasoru / ad).exists()]
    print(f"Eğitim dosyası: {len(egitim_dosyalari)}, şimdi açılan: {len(acilmamis_dosyalar)}")
    zip_arsivi.extractall(ham_klasoru, members=acilmamis_dosyalar)

# Önceki seçimi temizle (yalnızca bu kodun ürettiği klasör)
if secilen_klasoru.exists():
    shutil.rmtree(secilen_klasoru)

# Seçilen sınıfların fotoğraflarını png olarak kaydet
levha_fotograflari = {}  # levha adı -> {farklı levha numarası: [dosyalar]}
for levha_adi, sinif_numarasi in levha_siniflari.items():
    sinif_adi = str(sinif_numarasi) if uzanti == ".png" else f"{sinif_numarasi:05d}"
    kaynak_klasoru = ham_klasoru / egitim_on_eki / sinif_adi
    hedef_klasor = secilen_klasoru / levha_adi
    hedef_klasor.mkdir(parents=True)

    for kaynak_yolu in sorted(kaynak_klasoru.glob("*" + uzanti)):
        hedef_yolu = hedef_klasor / (kaynak_yolu.stem + ".png")
        # png aynen kopyalanır; ppm ise RGB olarak png'ye çevrilir
        if uzanti == ".png":
            shutil.copy2(kaynak_yolu, hedef_yolu)
        else:
            Image.open(kaynak_yolu).convert("RGB").save(hedef_yolu)
        levha_numarasi = kaynak_yolu.stem.split("_")[levha_sirasi]
        levha_fotograflari.setdefault(levha_adi, {}).setdefault(levha_numarasi, []).append(hedef_yolu)

# Tablo: levha, fotoğraf sayısı, farklı levha sayısı
print(f"{'levha':<28}{'fotoğraf':>10}{'farklı levha':>14}")
toplam_fotograf = 0
toplam_levha = 0
for levha_adi in levha_siniflari:
    fotograf_sayisi = len(list((secilen_klasoru / levha_adi).glob("*.png")))
    farkli_levha_sayisi = len(levha_fotograflari.get(levha_adi, {}))
    print(f"{levha_adi:<28}{fotograf_sayisi:>10}{farkli_levha_sayisi:>14}")
    toplam_fotograf += fotograf_sayisi
    toplam_levha += farkli_levha_sayisi
print(f"{'TOPLAM':<28}{toplam_fotograf:>10}{toplam_levha:>14}")

# Kontrol görseli: her levhadan 4 farklı levhanın birer fotoğrafı, yan yana iki blok
resim_boyutu = 120
yazi_yuksekligi = 28
blok_genisligi = 4 * resim_boyutu + 20
blok_yuksekligi = resim_boyutu + yazi_yuksekligi
satir_sayisi = (len(levha_siniflari) + 1) // 2
tablo = Image.new("RGB", (2 * blok_genisligi, satir_sayisi * blok_yuksekligi), "white")
cizim = ImageDraw.Draw(tablo)
yazi_tipi = ImageFont.load_default(size=18)

for blok_sirasi, levha_adi in enumerate(levha_siniflari):
    blok_x = (blok_sirasi % 2) * blok_genisligi
    blok_y = (blok_sirasi // 2) * blok_yuksekligi
    levha_numaralari = sorted(levha_fotograflari[levha_adi])
    for resim_sirasi in range(4):
        # Levhaları aralıklı seç, her birinin son (en yakın, en büyük) karesini al
        levha_numarasi = levha_numaralari[resim_sirasi * len(levha_numaralari) // 4]
        resim = Image.open(levha_fotograflari[levha_adi][levha_numarasi][-1]).convert("RGB")
        resim = resim.resize((resim_boyutu - 4, resim_boyutu - 4), Image.LANCZOS)
        tablo.paste(resim, (blok_x + resim_sirasi * resim_boyutu + 2, blok_y + 2))
    cizim.text((blok_x + 4, blok_y + resim_boyutu + 2), levha_adi, fill="black", font=yazi_tipi)

tablo.save(kontrol_yolu)
