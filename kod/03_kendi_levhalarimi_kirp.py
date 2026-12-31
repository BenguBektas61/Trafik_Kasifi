# Tekrar çalıştırma koruması
TEKRAR_CALISTIRMAYA_IZIN = False
if not TEKRAR_CALISTIRMAYA_IZIN:
    raise SystemExit("Bu kod veri hazırlığında bir kez çalıştırıldı, tekrar çalıştırılırsa veri bozulur. Bkz. README.")

import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
veri_klasoru = proje_klasoru / "veri" / "1_ham" / "kararlar"
kareler_klasoru = proje_klasoru / "veri" / "ara" / "kareler"
levhalar_klasoru = proje_klasoru / "veri" / "2_temiz" / "benim"
kontrol_klasoru = proje_klasoru / "veri" / "ara" / "kontrol_benim"

kenar_boslugu_orani = 1.2  # levhanın etrafında yaklaşık %10'ar boşluk (1.0 + 0.1 + 0.1)

# oneri.csv'yi oku
with open(veri_klasoru / "oneri.csv", encoding="utf-8-sig") as oneri_dosyasi:
    satirlar = list(csv.DictReader(oneri_dosyasi))

# Aynı karedeki bütün levha kutularını topla (komşu levhayı kırpmaya sokmamak için)
kutular_karelere_gore = {}
for satir in satirlar:
    if satir["genislik"] != "":
        sol = int(satir["sol"])
        ust = int(satir["ust"])
        sag = sol + int(satir["genislik"])
        alt = ust + int(satir["yukseklik"])
        kutular_karelere_gore.setdefault(satir["resim_adi"], []).append((satir["konum"], sol, ust, sag, alt))

# Önceki çalıştırmanın çıktılarını temizle (yalnızca bu kodun ürettiği jpg ve png dosyaları)
for cikti_klasoru in (levhalar_klasoru, kontrol_klasoru):
    cikti_klasoru.mkdir(exist_ok=True)
    for eski_dosya in cikti_klasoru.rglob("*"):
        if eski_dosya.suffix in (".jpg", ".png"):
            eski_dosya.unlink()
    # Boşalan levha klasörlerini de sil
    for eski_klasor in sorted(cikti_klasoru.glob("*"), reverse=True):
        if eski_klasor.is_dir() and not any(eski_klasor.iterdir()):
            eski_klasor.rmdir()

komsulu_kirpmalar = []

# Seçilen her levhayı kare (1:1) olarak kırp
for satir in satirlar:
    if satir["secildi"] != "evet" or satir["genislik"] == "" or satir["levha"] == "sil":
        continue

    resim = Image.open(kareler_klasoru / satir["resim_adi"]).convert("RGB")
    resim_genisligi, resim_yuksekligi = resim.size

    sol = int(satir["sol"])
    ust = int(satir["ust"])
    sag = sol + int(satir["genislik"])
    alt = ust + int(satir["yukseklik"])
    merkez_x = (sol + sag) / 2
    merkez_y = (ust + alt) / 2
    levha_boyutu = max(sag - sol, alt - ust)

    # Kutular elle çizildiği için kırpma levha kutusunun her kenardan %3 içini kapsasa yeter
    ic_sol = sol + (sag - sol) * 0.03
    ic_sag = sag - (sag - sol) * 0.03
    ic_ust = ust + (alt - ust) * 0.03
    ic_alt = alt - (alt - ust) * 0.03

    # Diğer levhaların kutuları (kendisi hariç)
    komsu_kutular = [
        kutu for kutu in kutular_karelere_gore[satir["resim_adi"]]
        if kutu[0] != satir["konum"]
    ]

    # Boşluğu %20'den %0'a doğru azalt, kareyi kaydırarak komşu levhasız bir yer ara
    secilen_kirpma = None
    for bosluk_orani in (1.2, 1.15, 1.1, 1.05, 1.0):
        kenar = min(levha_boyutu * bosluk_orani, resim_genisligi, resim_yuksekligi)
        # Karenin sol ve üst kenarı için izin verilen aralık (levhanın içini kapsasın, resimden taşmasın)
        en_kucuk_sol = max(ic_sag - kenar, 0)
        en_buyuk_sol = min(ic_sol, resim_genisligi - kenar)
        en_kucuk_ust = max(ic_alt - kenar, 0)
        en_buyuk_ust = min(ic_ust, resim_yuksekligi - kenar)
        if en_kucuk_sol > en_buyuk_sol or en_kucuk_ust > en_buyuk_ust:
            continue
        for adim_x in range(11):
            for adim_y in range(11):
                kirpma_solu = en_kucuk_sol + (en_buyuk_sol - en_kucuk_sol) * adim_x / 10
                kirpma_ustu = en_kucuk_ust + (en_buyuk_ust - en_kucuk_ust) * adim_y / 10
                komsu_var = False
                for _, komsu_sol, komsu_ust, komsu_sag, komsu_alt in komsu_kutular:
                    # Elle çizilen komşu kutunun etrafına %0,3'lük güvenlik payı ekle
                    komsu_sol, komsu_sag = komsu_sol - resim_genisligi * 0.001, komsu_sag + resim_genisligi * 0.001
                    komsu_ust, komsu_alt = komsu_ust - resim_yuksekligi * 0.001, komsu_alt + resim_yuksekligi * 0.001
                    if komsu_sol < kirpma_solu + kenar and komsu_sag > kirpma_solu and komsu_ust < kirpma_ustu + kenar and komsu_alt > kirpma_ustu:
                        komsu_var = True
                if not komsu_var:
                    # Levhayı ortalamaya en yakın olanı tercih et
                    merkezden_uzaklik = abs(adim_x - 5) + abs(adim_y - 5)
                    if secilen_kirpma is None or merkezden_uzaklik < secilen_kirpma[4]:
                        secilen_kirpma = (kirpma_solu, kirpma_ustu, kenar, bosluk_orani, merkezden_uzaklik)
        if secilen_kirpma is not None:
            break

    # Komşusuz kare bulunamadıysa levhayı sıkı kırp ve not et
    if secilen_kirpma is None:
        kenar = min(levha_boyutu, resim_genisligi, resim_yuksekligi)
        kirpma_solu = min(max(merkez_x - kenar / 2, 0), resim_genisligi - kenar)
        kirpma_ustu = min(max(merkez_y - kenar / 2, 0), resim_yuksekligi - kenar)
        secilen_kirpma = (kirpma_solu, kirpma_ustu, kenar, 1.0, 0)
        komsulu_kirpmalar.append(f"{satir['resim_adi']} {satir['konum']}")

    kirpma_solu, kirpma_ustu, kenar, _, _ = secilen_kirpma
    kirpilmis_resim = resim.crop((round(kirpma_solu), round(kirpma_ustu), round(kirpma_solu + kenar), round(kirpma_ustu + kenar)))

    # Kaydet: levhalar/<levha adı>/direk03_ust_dosya012_kare01.jpg
    levha_klasoru = levhalar_klasoru / satir["levha"]
    levha_klasoru.mkdir(exist_ok=True)
    dosya_adi = f"direk{int(satir['direk_no']):02d}_{satir['konum']}_{Path(satir['resim_adi']).stem}.jpg"
    kirpilmis_resim.save(levha_klasoru / dosya_adi, quality=95)

# Kontrol görselleri: her levha klasörü için bütün kırpmalar, altında adlarıyla
yazi_tipi = ImageFont.load_default(size=14)
hucre_boyutu = 220
yazi_yuksekligi = 36
sutun_sayisi = 8
for levha_klasoru in sorted(levhalar_klasoru.iterdir()):
    dosyalar = sorted(levha_klasoru.glob("*.jpg"))
    satir_sayisi = -(-len(dosyalar) // sutun_sayisi)
    tablo = Image.new("RGB", (sutun_sayisi * hucre_boyutu, satir_sayisi * (hucre_boyutu + yazi_yuksekligi)), "white")
    cizim = ImageDraw.Draw(tablo)
    for sira, dosya in enumerate(dosyalar):
        kucuk_resim = Image.open(dosya).convert("RGB")
        kucuk_resim.thumbnail((hucre_boyutu - 6, hucre_boyutu - 6))
        x_konumu = (sira % sutun_sayisi) * hucre_boyutu
        y_konumu = (sira // sutun_sayisi) * (hucre_boyutu + yazi_yuksekligi)
        tablo.paste(kucuk_resim, (x_konumu + 3, y_konumu + 3))
        # Adı iki satıra böl: direk_konum / dosya_kare
        ad_parcalari = dosya.stem.split("_", 2)
        cizim.text((x_konumu + 3, y_konumu + hucre_boyutu), "_".join(ad_parcalari[:2]), fill="black", font=yazi_tipi)
        cizim.text((x_konumu + 3, y_konumu + hucre_boyutu + 16), ad_parcalari[2], fill="black", font=yazi_tipi)
    tablo.save(kontrol_klasoru / f"{levha_klasoru.name}.png")

# Özet tablo: levha, kırpılmış resim sayısı, farklı direk sayısı
print(f"{'levha':<28}{'resim':>6}{'direk':>7}")
toplam_resim = 0
for levha_klasoru in sorted(levhalar_klasoru.iterdir()):
    dosyalar = list(levha_klasoru.glob("*.jpg"))
    direkler = {dosya.name.split("_")[0] for dosya in dosyalar}
    print(f"{levha_klasoru.name:<28}{len(dosyalar):>6}{len(direkler):>7}")
    toplam_resim += len(dosyalar)
print(f"{'TOPLAM':<28}{toplam_resim:>6}")
if komsulu_kirpmalar:
    print("Komşu levhasız kare bulunamayan kırpmalar:", komsulu_kirpmalar)
