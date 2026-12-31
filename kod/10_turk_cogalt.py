import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
turk_klasoru = proje_klasoru / "veri" / "2_temiz" / "turk"
turk_diger_klasoru = proje_klasoru / "veri" / "2_temiz" / "turk_diger"
son_klasoru = proje_klasoru / "veri" / "3_son"
egitim_klasoru = son_klasoru / "egitim"
kontrol_yolu = proje_klasoru / "veri" / "kontrol_gorselleri" / "cogaltma_kontrol.png"

# Ayarlar
cikti_boyutu = 224
levha_resim_sayisi = 200
dur_resim_sayisi = 300
diger_sinif_resim_sayisi = 10
beyaz_esigi = 200  # üç kanal da bunun üstündeyse beyaz sayılır
hale_esigi = 140
# Arka planı şeffaf ya da beyaz olmayan çizimler: levhanın bulunduğu kutu (sol, üst, sağ, alt)
elle_levha_kutulari = {
    "02_photo_2_1_jpg.png": (6, 6, 26, 29),  # arkasında manzara var
    "78_photo_78.png": (0, 0, 21, 32),  # mavi levha resmi dolduruyor, yalnızca yuvarlak köşeler açık renk
    "88_photo_88.png": (0, 0, 32, 31),
}
zemin_renkleri = [(135, 180, 225), (140, 140, 140), (90, 130, 70), (130, 100, 70), (232, 232, 232)]  # gök, gri, yeşil, kahve, beyaz

rastgele = random.Random(42)
gurultu_uretici = np.random.default_rng(42)

# Üretim planı: (çizim yolu, hedef levha, ad öneki, üretilecek sayı)
uretim_plani = []
for levha_klasoru in sorted(turk_klasoru.iterdir()):
    cizim_yollari = sorted(levha_klasoru.iterdir())
    hedef_sayi = dur_resim_sayisi if levha_klasoru.name == "01_dur" else levha_resim_sayisi
    for sira, cizim_yolu in enumerate(cizim_yollari):
        adet = hedef_sayi // len(cizim_yollari) + (1 if sira < hedef_sayi % len(cizim_yollari) else 0)
        uretim_plani.append((cizim_yolu, levha_klasoru.name, "turkcog_", adet))

sinif_cizimleri = {}  # sınıf numarası -> çizim yolları
for cizim_yolu in sorted(turk_diger_klasoru.glob("*.png")):
    sinif_cizimleri.setdefault(cizim_yolu.name.split("_")[0], []).append(cizim_yolu)
for sinif_numarasi, cizim_yollari in sorted(sinif_cizimleri.items()):
    for sira, cizim_yolu in enumerate(cizim_yollari):
        adet = diger_sinif_resim_sayisi // len(cizim_yollari) + (1 if sira < diger_sinif_resim_sayisi % len(cizim_yollari) else 0)
        uretim_plani.append((cizim_yolu, "diger", "turkdiger_", adet))

# Her çizimde levhayı arka plandan ayır
hazir_cizimler = []  # (çizim yolu, RGBA dizi, ayırma yöntemi)
for cizim_yolu, _, _, _ in uretim_plani:
    resim = np.array(Image.open(cizim_yolu).convert("RGBA"))
    koseler = [resim[0, 0], resim[0, -1], resim[-1, 0], resim[-1, -1]]

    if cizim_yolu.name in elle_levha_kutulari:
        sol, ust, sag, alt = elle_levha_kutulari[cizim_yolu.name]
        resim = resim[ust:alt, sol:sag]
        yontem = "elle kutu"
    elif resim[:, :, 3].min() < 250:
        yontem = "şeffaflık"
    elif all(kose[:3].min() >= beyaz_esigi for kose in koseler):
        # Yalnızca köşelere bağlı beyaz bölge arka plan (levhanın içindeki beyazlar kalır)
        beyazlar = np.where(resim[:, :, :3].min(axis=2) >= beyaz_esigi, 255, 0).astype(np.uint8)
        yukseklik, genislik = beyazlar.shape
        for kose_noktasi in [(0, 0), (genislik - 1, 0), (0, yukseklik - 1), (genislik - 1, yukseklik - 1)]:
            if beyazlar[kose_noktasi[1], kose_noktasi[0]] == 255:
                cv2.floodFill(beyazlar, None, kose_noktasi, 128, flags=4)
        # Kenarda noktalı beyaz hale kalmasın: arka plana komşu açık pikselleri de bir sıra temizle
        arka_plan = (beyazlar == 128).astype(np.uint8)
        hale = (cv2.dilate(arka_plan, np.ones((3, 3), np.uint8)) == 1) & (resim[:, :, :3].min(axis=2) >= hale_esigi)
        resim[(arka_plan == 1) | hale, 3] = 0
        yontem = "beyaz zemin"
    elif all(kose[:3].min() < beyaz_esigi for kose in koseler):
        yontem = "zemin yok (levha resmi dolduruyor)"
    else:
        raise SystemExit(f"DURDUM: arka planından emin olunamadı: {cizim_yolu.name}")

    # Levhanın sınırına göre kırp; levhanın çoğu silindiyse dur
    dolu_satirlar, dolu_sutunlar = np.nonzero(resim[:, :, 3] > 40)
    resim = resim[dolu_satirlar.min():dolu_satirlar.max() + 1, dolu_sutunlar.min():dolu_sutunlar.max() + 1]
    if (resim[:, :, 3] > 40).mean() < 0.4:
        raise SystemExit(f"DURDUM: levha arka plandan düzgün ayrılamadı: {cizim_yolu.name}")
    hazir_cizimler.append((cizim_yolu, resim, yontem))

# Önceki çalıştırmanın çoğaltılmış dosyalarını sil
for desen in ["turkcog_*", "turkdiger_*"]:
    for eski_dosya in son_klasoru.rglob(desen):
        eski_dosya.unlink()

# Resimleri üret
uretilenler = {}  # levha adı -> üretilen dosyalar
levha_sayaclari = {}
for (cizim_yolu, levha_adi, on_ek, adet), (_, cizim, _) in zip(uretim_plani, hazir_cizimler):
    hedef_klasor = egitim_klasoru / levha_adi
    hedef_klasor.mkdir(parents=True, exist_ok=True)

    # Saydam kenarlarda hale olmasın diye renkleri alfa ile çarp, sonra büyüt
    carpilmis = cizim.astype(np.float32)
    carpilmis[:, :, :3] *= carpilmis[:, :, 3:] / 255
    olcek = 448 / max(cizim.shape[:2])
    buyuk = cv2.resize(carpilmis, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_CUBIC).clip(0, 255)
    genislik, yukseklik = buyuk.shape[1], buyuk.shape[0]
    koseler = np.float32([[0, 0], [genislik, 0], [genislik, yukseklik], [0, yukseklik]])
    dis_hatlar, _ = cv2.findContours((buyuk[:, :, 3] > 100).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    levha_noktalari = np.concatenate(dis_hatlar).astype(np.float32)

    for _ in range(adet):
        # Döndürme (±15 derece) ve hafif perspektif
        aci = np.radians(rastgele.uniform(-15, 15))
        donme = np.array([[np.cos(aci), -np.sin(aci)], [np.sin(aci), np.cos(aci)]], dtype=np.float32)
        yeni_koseler = (koseler - koseler.mean(axis=0)) @ donme.T
        for kose_sirasi in range(4):
            yeni_koseler[kose_sirasi] += [rastgele.uniform(-0.05, 0.05) * 448, rastgele.uniform(-0.05, 0.05) * 448]
        perspektif = cv2.getPerspectiveTransform(koseler, np.float32(yeni_koseler))

        # Levha karenin %60-95'ini kaplasın, merkezden biraz kaysın, kare dışına taşmasın
        donmus_noktalar = cv2.perspectiveTransform(levha_noktalari, perspektif).reshape(-1, 2)
        en_kucuk = donmus_noktalar.min(axis=0)
        en_buyuk = donmus_noktalar.max(axis=0)
        kucultme = rastgele.uniform(0.60, 0.95) * cikti_boyutu / (en_buyuk - en_kucuk).max()
        boyut = (en_buyuk - en_kucuk) * kucultme
        konum = []
        for eksen in range(2):
            bosluk = cikti_boyutu - boyut[eksen]
            konum.append(min(max(bosluk / 2 + rastgele.uniform(-0.08, 0.08) * cikti_boyutu, 0), bosluk))
        yerlestirme = np.array([
            [kucultme, 0, konum[0] - en_kucuk[0] * kucultme],
            [0, kucultme, konum[1] - en_kucuk[1] * kucultme],
            [0, 0, 1],
        ])
        levha = cv2.warpPerspective(buyuk, yerlestirme @ perspektif, (cikti_boyutu, cikti_boyutu), flags=cv2.INTER_LINEAR)

        # Arka plan: düz renk, yumuşak gradyan veya gürültülü doku
        zemin_turu = rastgele.choice(["duz", "gradyan", "doku"])
        renk = np.array(rastgele.choice(zemin_renkleri), np.float32) * rastgele.uniform(0.6, 1.1)
        zemin = np.ones((cikti_boyutu, cikti_boyutu, 3), np.float32) * renk
        if zemin_turu == "gradyan":
            ikinci_renk = np.array(rastgele.choice(zemin_renkleri), np.float32) * rastgele.uniform(0.6, 1.1)
            gecis = np.linspace(0, 1, cikti_boyutu, dtype=np.float32)
            gecis = gecis[:, None, None] if rastgele.random() < 0.7 else gecis[None, :, None]
            zemin = zemin * (1 - gecis) + ikinci_renk * gecis
        elif zemin_turu == "doku":
            lekeler = gurultu_uretici.normal(0, 25, (14, 14)).astype(np.float32)
            lekeler = cv2.resize(lekeler, (cikti_boyutu, cikti_boyutu), interpolation=cv2.INTER_CUBIC)
            zemin += (lekeler + gurultu_uretici.normal(0, 10, (cikti_boyutu, cikti_boyutu)))[:, :, None]

        # Levhayı arka plana yapıştır
        sonuc = levha[:, :, :3] + zemin.clip(0, 255) * (1 - levha[:, :, 3:] / 255)

        # Kontrast ve parlaklık: üç kanala aynı işlem (renk tonu değişmez)
        ortalama = sonuc.mean()
        sonuc = (sonuc - ortalama) * rastgele.uniform(0.7, 1.25) + ortalama
        sonuc = (sonuc * rastgele.uniform(0.6, 1.25)).clip(0, 255).astype(np.uint8)

        # Bazılarına hafif bulanıklık, bazılarına düşük çözünürlük etkisi
        if rastgele.random() < 0.3:
            sonuc = cv2.GaussianBlur(sonuc, (0, 0), rastgele.uniform(0.5, 1.5))
        if rastgele.random() < 0.3:
            kucuk_boyut = rastgele.randint(32, 96)
            sonuc = cv2.resize(sonuc, (kucuk_boyut, kucuk_boyut), interpolation=cv2.INTER_AREA)
            sonuc = cv2.resize(sonuc, (cikti_boyutu, cikti_boyutu), interpolation=cv2.INTER_LINEAR)

        sayac_anahtari = (levha_adi, on_ek)
        levha_sayaclari[sayac_anahtari] = levha_sayaclari.get(sayac_anahtari, 0) + 1
        dosya_yolu = hedef_klasor / f"{on_ek}{cizim_yolu.stem}_{levha_sayaclari[sayac_anahtari]:03d}.png"
        Image.fromarray(sonuc, "RGB").save(dosya_yolu, compress_level=1)
        uretilenler.setdefault(levha_adi, []).append(dosya_yolu)

# Kontrol görseli: her levhadan 4, diger'den 8 örnek, altında klasör adı
kucuk = 112
yazi_yuksekligi = 24
blok_genisligi = 4 * kucuk + 16
blok_yuksekligi = kucuk + yazi_yuksekligi
levha_adlari = sorted(ad for ad in uretilenler if ad != "diger")
satir_sayisi = (len(levha_adlari) + 1) // 2
tablo = Image.new("RGB", (2 * blok_genisligi, (satir_sayisi + 1) * blok_yuksekligi), "white")
kalem = ImageDraw.Draw(tablo)
yazi_tipi = ImageFont.truetype("arial.ttf", 17)
ornek_bloklari = [(ad, 4, (sira % 2) * blok_genisligi, (sira // 2) * blok_yuksekligi) for sira, ad in enumerate(levha_adlari)]
ornek_bloklari.append(("diger", 8, 0, satir_sayisi * blok_yuksekligi))
for levha_adi, ornek_sayisi, blok_x, blok_y in ornek_bloklari:
    for sira, dosya_yolu in enumerate(rastgele.sample(uretilenler[levha_adi], ornek_sayisi)):
        tablo.paste(Image.open(dosya_yolu).resize((kucuk - 2, kucuk - 2), Image.LANCZOS), (blok_x + sira * kucuk, blok_y))
    kalem.text((blok_x + 2, blok_y + kucuk), levha_adi, fill="black", font=yazi_tipi)
tablo.save(kontrol_yolu)

# Tablo: eğitimdeki resimlerin kaynaklara göre dağılımı (diskteki dosyalar sayılır)
kaynaklar = ["benim_", "internet_", "gtsrb_", "gtsrbdiger_", "turkcog_", "turkdiger_"]
basliklar = [kaynak.rstrip("_") for kaynak in kaynaklar] + ["toplam"]
print("Eğitim")
print(f"{'levha':<28}" + "".join(f"{baslik:>12}" for baslik in basliklar))
sutun_toplamlari = [0] * len(basliklar)
for levha_klasoru in sorted(egitim_klasoru.iterdir()):
    sayilar = [len(list(levha_klasoru.glob(kaynak + "*"))) for kaynak in kaynaklar]
    sayilar.append(sum(sayilar))
    sutun_toplamlari = [toplam + sayi for toplam, sayi in zip(sutun_toplamlari, sayilar)]
    print(f"{levha_klasoru.name:<28}" + "".join(f"{sayi:>12}" for sayi in sayilar))
print(f"{'TOPLAM':<28}" + "".join(f"{sayi:>12}" for sayi in sutun_toplamlari))

# veri/son genel toplamı (kaynak × grup)
gruplar = ["egitim", "dogrulama", "test"]
print(f"\n{'kaynak':<28}{'eğitim':>12}{'doğrulama':>12}{'test':>12}{'toplam':>12}")
grup_toplamlari = [0, 0, 0]
for kaynak in kaynaklar:
    sayilar = [len(list((son_klasoru / grup).glob("*/" + kaynak + "*"))) for grup in gruplar]
    grup_toplamlari = [toplam + sayi for toplam, sayi in zip(grup_toplamlari, sayilar)]
    print(f"{kaynak.rstrip('_'):<28}" + "".join(f"{sayi:>12}" for sayi in sayilar + [sum(sayilar)]))
print(f"{'TOPLAM':<28}" + "".join(f"{sayi:>12}" for sayi in grup_toplamlari + [sum(grup_toplamlari)]))

# Arka planın nasıl ayrıldığı
print("\nArka plan ayırma:")
for yontem in sorted({kayit[2] for kayit in hazir_cizimler}):
    print(f"  {yontem}: {sum(1 for kayit in hazir_cizimler if kayit[2] == yontem)} çizim")
