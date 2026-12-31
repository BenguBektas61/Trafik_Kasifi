import shutil
from pathlib import Path

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
benim_klasoru = proje_klasoru / "veri" / "2_temiz" / "benim"
internet_klasoru = proje_klasoru / "veri" / "2_temiz" / "internet"
son_klasoru = proje_klasoru / "veri" / "3_son"

# Bütün resimleri teste gidecek levhalar
tamami_test_levhalari = [
    "01_dur", "02_yol_ver", "03_girisi_olmayan_yol", "05_gecmek_yasak",
    "06_soldan_gidiniz", "07_hiz_30", "09_yaya_gecidi", "11_isikli_isaret",
    "22_ada_etrafindan", "23_park_yasak", "24_durak",
]

# Direk numarasına göre ayrılan levhalar
egitim_direkleri = {
    "10_okul_gecidi": [2, 27, 28, 29],
    "14_kasisli_yol": [29],
    "diger": [5, 6, 9, 13, 16, 20, 23, 26],
}
test_direkleri = {
    "10_okul_gecidi": [30, 31, 32],
    "14_kasisli_yol": [30],
    "diger": [3, 12, 15, 18, 21, 25, 36],
}

kopyalanacaklar = []  # (kaynak dosya, taraf, levha adı, yeni ad)
direk_taraflari = {}  # direk_no -> {taraf: [levha adları]}

# Benim resimlerimin hangi tarafa gideceğini belirle
for levha_klasoru in sorted(benim_klasoru.iterdir()):
    levha_adi = levha_klasoru.name
    for resim_yolu in sorted(levha_klasoru.glob("*.jpg")):
        direk_no = int(resim_yolu.name.split("_")[0].replace("direk", ""))

        if levha_adi in tamami_test_levhalari:
            taraf = "test"
        elif direk_no in egitim_direkleri.get(levha_adi, []):
            taraf = "egitim"
        elif direk_no in test_direkleri.get(levha_adi, []):
            taraf = "test"
        else:
            raise SystemExit(f"DURDUM: listede olmayan direk: {levha_adi} / direk{direk_no:02d} ({resim_yolu.name})")

        kopyalanacaklar.append((resim_yolu, taraf, levha_adi, "benim_" + resim_yolu.name))
        direk_taraflari.setdefault(direk_no, {}).setdefault(taraf, set()).add(levha_adi)

# İnternet resimlerinin tamamı eğitime gider (direk numaraları yok)
for levha_klasoru in sorted(internet_klasoru.iterdir()):
    if not levha_klasoru.is_dir():
        continue
    for resim_yolu in sorted(levha_klasoru.glob("*.jpg")):
        kopyalanacaklar.append((resim_yolu, "egitim", levha_klasoru.name, "internet_" + resim_yolu.name))

# Aynı direk hem eğitimde hem testte olamaz (bütün levhalar birlikte)
bolunen_direkler = [
    f"direk{direk_no:02d}: eğitimde {sorted(taraflar['egitim'])}, testte {sorted(taraflar['test'])}"
    for direk_no, taraflar in sorted(direk_taraflari.items())
    if len(taraflar) > 1
]
if bolunen_direkler:
    raise SystemExit("HATA: iki tarafa bölünen direk var:\n" + "\n".join(bolunen_direkler))

# Kontroller geçtiyse veri/son klasörünü baştan kur
if son_klasoru.exists():
    shutil.rmtree(son_klasoru)

# Resimleri kopyala (asıl dosyalar olduğu gibi kalır)
for resim_yolu, taraf, levha_adi, yeni_ad in kopyalanacaklar:
    hedef_klasor = son_klasoru / taraf / levha_adi
    hedef_klasor.mkdir(parents=True, exist_ok=True)
    shutil.copy2(resim_yolu, hedef_klasor / yeni_ad)

# Tabloyu kopyalanan dosyaları sayarak yazdır
print(f"{'levha':<26}{'eğitim':>8}{'test':>6}{'toplam':>8}")
toplam_egitim = 0
toplam_test = 0
for levha_adi in sorted({kayit[2] for kayit in kopyalanacaklar}):
    egitim_sayisi = len(list((son_klasoru / "egitim" / levha_adi).glob("*.jpg")))
    test_sayisi = len(list((son_klasoru / "test" / levha_adi).glob("*.jpg")))
    print(f"{levha_adi:<26}{egitim_sayisi:>8}{test_sayisi:>6}{egitim_sayisi + test_sayisi:>8}")
    toplam_egitim += egitim_sayisi
    toplam_test += test_sayisi
print(f"{'TOPLAM':<26}{toplam_egitim:>8}{toplam_test:>6}{toplam_egitim + toplam_test:>8}")
