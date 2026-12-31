import random
import shutil
from pathlib import Path

from PIL import Image

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
secilen_klasoru = proje_klasoru / "veri" / "2_temiz" / "gtsrb"
son_klasoru = proje_klasoru / "veri" / "3_son"

# Ayarlar
en_kucuk_boyut = 30
egitim_siniri = 600
kare_sayisi = 5  # doğrulama ve testte her track'ten alınan kare
test_levhalari = [
    "04_tasit_trafigine_kapali", "08_hiz_50", "12_yol_calismasi", "13_dikkat",
    "15_kaygan_yol", "16_sola_viraj", "17_saga_viraj", "18_ileri_mecburi",
    "19_ileriden_saga", "20_ileriden_sola", "21_sagdan_gidiniz",
]
gruplar = ["egitim", "dogrulama", "test"]

rastgele = random.Random(42)
kopyalanacaklar = []  # (kaynak dosya, grup, levha adı)
track_gruplari = {}  # (levha adı, track) -> grupları
kucuk_sayisi = 0
eksik_kareli_trackler = []

for levha_klasoru in sorted(secilen_klasoru.iterdir()):
    levha_adi = levha_klasoru.name

    # Küçük fotoğrafları atla, kalanları track'lerine göre topla
    track_kareleri = {}
    for resim_yolu in sorted(levha_klasoru.glob("*.png")):
        with Image.open(resim_yolu) as resim:
            genislik, yukseklik = resim.size
        if genislik < en_kucuk_boyut or yukseklik < en_kucuk_boyut:
            kucuk_sayisi += 1
            continue
        track_kareleri.setdefault(resim_yolu.stem.split("_")[1], []).append(resim_yolu)

    # Track'leri karıştır ve gruplara ayır
    trackler = sorted(track_kareleri)
    rastgele.shuffle(trackler)
    dogrulama_track_sayisi = 1 if len(trackler) < 10 else 2
    test_track_sayisi = 0
    if levha_adi in test_levhalari:
        test_track_sayisi = 2 if len(trackler) < 10 else 3
    grup_trackleri = {
        "dogrulama": trackler[:dogrulama_track_sayisi],
        "test": trackler[dogrulama_track_sayisi:dogrulama_track_sayisi + test_track_sayisi],
        "egitim": trackler[dogrulama_track_sayisi + test_track_sayisi:],
    }

    # Eğitimde her track'ten kaç kare alınacağını belirle: sınıra kadar sırayla birer birer dağıt
    egitim_kotalari = {track: 0 for track in grup_trackleri["egitim"]}
    egitim_hedefi = min(egitim_siniri, sum(len(track_kareleri[track]) for track in egitim_kotalari))
    while sum(egitim_kotalari.values()) < egitim_hedefi:
        for track in egitim_kotalari:
            if egitim_kotalari[track] < len(track_kareleri[track]) and sum(egitim_kotalari.values()) < egitim_hedefi:
                egitim_kotalari[track] += 1

    # Her track'ten eşit aralıklı kareleri seç
    for grup in gruplar:
        for track in grup_trackleri[grup]:
            kareler = track_kareleri[track]
            if grup == "egitim":
                alinacak_sayi = egitim_kotalari[track]
            else:
                alinacak_sayi = min(kare_sayisi, len(kareler))
                if alinacak_sayi < kare_sayisi:
                    eksik_kareli_trackler.append(f"{levha_adi} track {track}: {alinacak_sayi} kare")
            for sira in range(alinacak_sayi):
                kare_yolu = kareler[int((sira + 0.5) * len(kareler) / alinacak_sayi)]
                kopyalanacaklar.append((kare_yolu, grup, levha_adi))
                track_gruplari.setdefault((levha_adi, track), set()).add(grup)

# Aynı track iki grupta olamaz
bolunen_trackler = [anahtar for anahtar, track_grubu in track_gruplari.items() if len(track_grubu) > 1]
if bolunen_trackler:
    raise SystemExit(f"HATA: iki gruba bölünen track var: {bolunen_trackler}")

# Önceki çalıştırmanın gtsrb_ dosyalarını sil (benim_ ve internet_ dosyaları kalır)
for eski_dosya in son_klasoru.rglob("gtsrb_*"):
    eski_dosya.unlink()

# Seçilen kareleri kopyala
for kare_yolu, grup, levha_adi in kopyalanacaklar:
    hedef_klasor = son_klasoru / grup / levha_adi
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    shutil.copy2(kare_yolu, hedef_klasor / ("gtsrb_" + kare_yolu.name))

# Tablo: diskteki gtsrb_ dosyaları sayılır (foto / track)
print(f"Atlanan küçük fotoğraf: {kucuk_sayisi}")
print(f"{'levha':<28}{'eğitim':>12}{'doğrulama':>12}{'test':>12}{'toplam':>12}")
toplam_fotograf = {grup: 0 for grup in gruplar}
toplam_track = {grup: 0 for grup in gruplar}
for levha_adi in sorted({kayit[2] for kayit in kopyalanacaklar}):
    hucreler = []
    levha_fotografi = 0
    levha_tracki = 0
    for grup in gruplar:
        dosyalar = list((son_klasoru / grup / levha_adi).glob("gtsrb_*.png"))
        track_sayisi = len({dosya.stem.split("_")[2] for dosya in dosyalar})
        hucreler.append(f"{len(dosyalar)} / {track_sayisi}")
        toplam_fotograf[grup] += len(dosyalar)
        toplam_track[grup] += track_sayisi
        levha_fotografi += len(dosyalar)
        levha_tracki += track_sayisi
    hucreler.append(f"{levha_fotografi} / {levha_tracki}")
    print(f"{levha_adi:<28}" + "".join(f"{hucre:>12}" for hucre in hucreler))
hucreler = [f"{toplam_fotograf[grup]} / {toplam_track[grup]}" for grup in gruplar]
hucreler.append(f"{sum(toplam_fotograf.values())} / {sum(toplam_track.values())}")
print(f"{'TOPLAM':<28}" + "".join(f"{hucre:>12}" for hucre in hucreler))

# veri/son içindeki her şeyin genel toplamı
print(f"\n{'kaynak':<28}{'eğitim':>12}{'doğrulama':>12}{'test':>12}{'toplam':>12}")
for kaynak in ["benim_", "internet_", "gtsrb_", ""]:
    sayilar = [sum(1 for dosya in (son_klasoru / grup).rglob(kaynak + "*") if dosya.is_file()) for grup in gruplar]
    kaynak_adi = kaynak.rstrip("_") or "TOPLAM"
    print(f"{kaynak_adi:<28}" + "".join(f"{sayi:>12}" for sayi in sayilar + [sum(sayilar)]))

if eksik_kareli_trackler:
    print("\n5'ten az karesi olan doğrulama/test track'leri:", eksik_kareli_trackler)
