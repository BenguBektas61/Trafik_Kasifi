import csv
import io
import random
import shutil
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
turk_siniflar_klasoru = proje_klasoru / "veri" / "1_ham" / "turk_tamami" / "Trafik" / "Trafik"
turk_diger_klasoru = proje_klasoru / "veri" / "2_temiz" / "turk_diger"
gtsrb_egitim_klasoru = proje_klasoru / "veri" / "1_ham" / "gtsrb_acilmis" / "Train"
gtsrb_zip_yolu = proje_klasoru / "veri" / "1_ham" / "gtsrb.zip"
son_klasoru = proje_klasoru / "veri" / "3_son"
turk_kontrol_yolu = proje_klasoru / "veri" / "kontrol_gorselleri" / "turk_diger_kontrol.png"
gtsrb_kontrol_yolu = proje_klasoru / "veri" / "kontrol_gorselleri" / "gtsrb_diger_kontrol.png"

# Ayarlar
secilen_turk_siniflari = [1, 3, 4, 5, 10, 11, 13, 14, 21, 36, 40, 41, 42, 43, 44, 48, 49, 50, 60, 61, 67, 77, 80, 81, 83]
diger_gtsrb_siniflari = [0, 3, 4, 5, 6, 7, 8, 10, 11, 12, 16, 21, 24, 29, 30, 31, 32, 36, 37, 41, 42]
en_kucuk_boyut = 30
egitim_siniri = 30  # sınıf başına eğitim karesi
kare_sayisi = 3  # doğrulama ve testte her track'ten alınan kare
gruplar = ["egitim", "dogrulama", "test"]
kirpma_kutulari = {  # 31 numaralı çizimlerde yalnızca levha kalsın
    "31_hiz-sinirlamasi-sonu-levhasi-normal-perf-b190_jpg.png": (186, 54, 836, 704),
    "31_images.png": (20, 15, 168, 164),
    "31_images_jpg.png": (51, 0, 238, 178),
    "31_indir.png": (9, 9, 216, 216),
    "31_indir_jpg.png": (5, 5, 220, 220),
    "31_T087.png": (4, 4, 206, 206),
}

# A) Türk seti: seçilmeyen sınıfların orijinal çizimlerini al
turk_diger_klasoru.mkdir(exist_ok=True)
for eski_dosya in turk_diger_klasoru.glob("*.png"):
    eski_dosya.unlink()

turk_dosyalari = []
alinan_turk_siniflari = set()
for sinif_klasoru in sorted(turk_siniflar_klasoru.iterdir(), key=lambda klasor: int(klasor.name)):
    sinif_numarasi = int(sinif_klasoru.name)
    if sinif_numarasi in secilen_turk_siniflari:
        continue
    for resim_yolu in sorted(sinif_klasoru.iterdir()):
        if resim_yolu.name.lower().startswith("aug"):
            continue
        # Saydam zemin beyaz olsun, sonuç RGB olsun
        resim = Image.open(resim_yolu).convert("RGBA")
        beyaz_zemin = Image.new("RGBA", resim.size, (255, 255, 255, 255))
        beyaz_zemin.alpha_composite(resim)
        # jpg kaynaklılarda ada _jpg ekle (images.png ile images.jpg çakışmasın)
        uzanti_eki = "_jpg" if resim_yolu.suffix.lower() == ".jpg" else ""
        hedef_yolu = turk_diger_klasoru / f"{sinif_numarasi:02d}_{resim_yolu.stem}{uzanti_eki}.png"
        if hedef_yolu.exists():
            raise SystemExit(f"DURDUM: aynı ada sahip iki çizim var: {hedef_yolu.name}")
        temiz_resim = beyaz_zemin.convert("RGB")
        # Levhanın altındaki yazıyı ve fazla boşluğu kes (sol, üst, sağ, alt)
        if hedef_yolu.name in kirpma_kutulari:
            temiz_resim = temiz_resim.crop(kirpma_kutulari[hedef_yolu.name])
        temiz_resim.save(hedef_yolu)
        turk_dosyalari.append(hedef_yolu)
        alinan_turk_siniflari.add(sinif_numarasi)

# B) GTSRB: fotoğraf boyutlarını zip içindeki Train.csv'den oku
with zipfile.ZipFile(gtsrb_zip_yolu) as zip_arsivi:
    csv_metni = zip_arsivi.read("Train.csv").decode("utf-8")
sinif_trackleri = {}  # sınıf -> {track: [dosyalar]}
for satir in csv.DictReader(io.StringIO(csv_metni)):
    sinif_numarasi = int(satir["ClassId"])
    if sinif_numarasi not in diger_gtsrb_siniflari:
        continue
    if int(satir["Width"]) < en_kucuk_boyut or int(satir["Height"]) < en_kucuk_boyut:
        continue
    dosya_adi = Path(satir["Path"]).name
    resim_yolu = gtsrb_egitim_klasoru / str(sinif_numarasi) / dosya_adi
    track = dosya_adi.split("_")[1]
    sinif_trackleri.setdefault(sinif_numarasi, {}).setdefault(track, []).append(resim_yolu)

rastgele = random.Random(42)
kopyalanacaklar = []  # (kaynak dosya, grup)
track_gruplari = {}  # (sınıf, track) -> grupları
for sinif_numarasi in diger_gtsrb_siniflari:
    track_kareleri = sinif_trackleri[sinif_numarasi]

    # Track'leri karıştır: 1 doğrulama, 1 test, kalanı eğitim
    trackler = sorted(track_kareleri)
    rastgele.shuffle(trackler)
    grup_trackleri = {"dogrulama": trackler[:1], "test": trackler[1:2], "egitim": trackler[2:]}

    # Eğitimde 30 kareyi track'lere sırayla birer birer dağıt
    egitim_kotalari = {track: 0 for track in grup_trackleri["egitim"]}
    egitim_hedefi = min(egitim_siniri, sum(len(track_kareleri[track]) for track in egitim_kotalari))
    while sum(egitim_kotalari.values()) < egitim_hedefi:
        for track in egitim_kotalari:
            if egitim_kotalari[track] < len(track_kareleri[track]) and sum(egitim_kotalari.values()) < egitim_hedefi:
                egitim_kotalari[track] += 1

    # Her track'ten eşit aralıklı kareleri seç
    for grup in gruplar:
        for track in grup_trackleri[grup]:
            kareler = sorted(track_kareleri[track])
            if grup == "egitim":
                alinacak_sayi = egitim_kotalari[track]
            else:
                alinacak_sayi = min(kare_sayisi, len(kareler))
            for sira in range(alinacak_sayi):
                kare_yolu = kareler[int((sira + 0.5) * len(kareler) / alinacak_sayi)]
                kopyalanacaklar.append((kare_yolu, grup))
                track_gruplari.setdefault((sinif_numarasi, track), set()).add(grup)

# Aynı track iki grupta olamaz
if any(len(track_grubu) > 1 for track_grubu in track_gruplari.values()):
    raise SystemExit("HATA: iki gruba bölünen track var")

# Önceki çalıştırmanın gtsrbdiger_ dosyalarını sil, sonra yeniden kopyala
for eski_dosya in son_klasoru.rglob("gtsrbdiger_*"):
    eski_dosya.unlink()
for kare_yolu, grup in kopyalanacaklar:
    hedef_klasor = son_klasoru / grup / "diger"
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    shutil.copy2(kare_yolu, hedef_klasor / ("gtsrbdiger_" + kare_yolu.name))

# C) Kontrol görseli: bütün Türk çizimleri, altında dosya adı
yazi_tipi = ImageFont.load_default(size=14)
hucre_boyutu = 190
yazi_yuksekligi = 40
sutun_sayisi = 8
satir_sayisi = -(-len(turk_dosyalari) // sutun_sayisi)
tablo = Image.new("RGB", (sutun_sayisi * hucre_boyutu, satir_sayisi * (hucre_boyutu + yazi_yuksekligi)), "white")
cizim = ImageDraw.Draw(tablo)
for sira, dosya_yolu in enumerate(turk_dosyalari):
    # Küçük çizimleri de hücreyi dolduracak kadar büyüt (oranı bozmadan)
    kucuk_resim = ImageOps.contain(Image.open(dosya_yolu), (hucre_boyutu - 16, hucre_boyutu - 16), Image.LANCZOS)
    x_konumu = (sira % sutun_sayisi) * hucre_boyutu
    y_konumu = (sira // sutun_sayisi) * (hucre_boyutu + yazi_yuksekligi)
    tablo.paste(kucuk_resim, (x_konumu + 8, y_konumu + 8))
    cizim.text((x_konumu + 8, y_konumu + hucre_boyutu), dosya_yolu.name[:26] + "\n" + dosya_yolu.name[26:], fill="black", font=yazi_tipi)
    cizim.rectangle((x_konumu, y_konumu, x_konumu + hucre_boyutu - 1, y_konumu + hucre_boyutu + yazi_yuksekligi - 1), outline="gray")
tablo.save(turk_kontrol_yolu)

# Kontrol görseli: her GTSRB sınıfından 2 farklı track'ten birer fotoğraf
resim_boyutu = 130
blok_genisligi = 2 * resim_boyutu + 20
blok_yuksekligi = resim_boyutu + 28
blok_sutun_sayisi = 4
blok_satir_sayisi = -(-len(diger_gtsrb_siniflari) // blok_sutun_sayisi)
tablo = Image.new("RGB", (blok_sutun_sayisi * blok_genisligi, blok_satir_sayisi * blok_yuksekligi), "white")
cizim = ImageDraw.Draw(tablo)
for blok_sirasi, sinif_numarasi in enumerate(diger_gtsrb_siniflari):
    blok_x = (blok_sirasi % blok_sutun_sayisi) * blok_genisligi
    blok_y = (blok_sirasi // blok_sutun_sayisi) * blok_yuksekligi
    trackler = sorted(sinif_trackleri[sinif_numarasi])
    for resim_sirasi, track in enumerate([trackler[0], trackler[len(trackler) // 2]]):
        resim = Image.open(sorted(sinif_trackleri[sinif_numarasi][track])[-1]).convert("RGB")
        resim = resim.resize((resim_boyutu - 4, resim_boyutu - 4), Image.LANCZOS)
        tablo.paste(resim, (blok_x + resim_sirasi * resim_boyutu + 2, blok_y + 2))
    cizim.text((blok_x + 4, blok_y + resim_boyutu + 2), f"sınıf {sinif_numarasi}", fill="black", font=ImageFont.truetype("arial.ttf", 18))
tablo.save(gtsrb_kontrol_yolu)

# D) Tablolar: diskteki dosyalar sayılır
print(f"Türk seti: {len(alinan_turk_siniflari)} sınıftan {len(turk_dosyalari)} çizim alındı")
for baslik, levha_deseni, kaynaklar in [
    ("diger sınıfı", "diger", ["benim_", "gtsrbdiger_"]),
    ("veri/son genel", "*", ["benim_", "internet_", "gtsrb_", "gtsrbdiger_"]),
]:
    print(f"\n{baslik:<20}{'eğitim':>10}{'doğrulama':>12}{'test':>8}{'toplam':>9}")
    grup_toplamlari = [0, 0, 0]
    for kaynak in kaynaklar:
        sayilar = [len(list((son_klasoru / grup).glob(f"{levha_deseni}/{kaynak}*"))) for grup in gruplar]
        grup_toplamlari = [toplam + sayi for toplam, sayi in zip(grup_toplamlari, sayilar)]
        print(f"{kaynak.rstrip('_'):<20}{sayilar[0]:>10}{sayilar[1]:>12}{sayilar[2]:>8}{sum(sayilar):>9}")
    print(f"{'TOPLAM':<20}{grup_toplamlari[0]:>10}{grup_toplamlari[1]:>12}{grup_toplamlari[2]:>8}{sum(grup_toplamlari):>9}")
