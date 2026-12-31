import csv
import random
from pathlib import Path

# Klasör yolları (proje klasörüne göre)
proje_klasoru = Path(__file__).resolve().parent.parent
benim_klasoru = proje_klasoru / "veri" / "2_temiz" / "benim"
model1_test_klasoru = proje_klasoru / "veri" / "3_son" / "test"
kat_listesi_yolu = proje_klasoru / "veri" / "kat_listesi.csv"

kat_numaralari = [1, 2, 3]
rastgele = random.Random(42)

# Fotoğrafları oku: ad "direk29_alt_..." biçiminde, veri setindeki adın başında benim_ var
fotograflar = []
for sinif_klasoru in sorted(benim_klasoru.iterdir()):
    for resim_yolu in sorted(sinif_klasoru.glob("*.jpg")):
        dosya_adi = "benim_" + resim_yolu.name
        model1_testi = "evet" if (model1_test_klasoru / sinif_klasoru.name / dosya_adi).exists() else "hayır"
        fotograflar.append({
            "dosya": dosya_adi,
            "sinif": sinif_klasoru.name,
            "direk": resim_yolu.name.split("_")[0],
            "model1_testi": model1_testi,
        })
siniflar = sorted({fotograf["sinif"] for fotograf in fotograflar})

# Direkleri katlara dağıt: her direk yalnızca bir kata gider (farklı sınıflarda olsa da)
direk_katlari = {}
for sinif_adi in siniflar:
    sinif_direkleri = sorted({fotograf["direk"] for fotograf in fotograflar if fotograf["sinif"] == sinif_adi})
    rastgele.shuffle(sinif_direkleri)
    for direk in sinif_direkleri:
        if direk in direk_katlari:
            continue
        # Bu sınıfın en az direği olan kata ver; eşitlikte toplam fotoğrafı en az olana
        sinif_direk_sayilari = {kat: sum(1 for diger_direk in sinif_direkleri if direk_katlari.get(diger_direk) == kat) for kat in kat_numaralari}
        kat_fotograf_sayilari = {kat: sum(1 for fotograf in fotograflar if direk_katlari.get(fotograf["direk"]) == kat) for kat in kat_numaralari}
        en_az_sayi = min((sinif_direk_sayilari[kat], kat_fotograf_sayilari[kat], kat) for kat in kat_numaralari)
        direk_katlari[direk] = en_az_sayi[2]
for fotograf in fotograflar:
    fotograf["kat"] = direk_katlari[fotograf["direk"]]

# Kontroller
for direk in direk_katlari:
    if len({fotograf["kat"] for fotograf in fotograflar if fotograf["direk"] == direk}) != 1:
        raise SystemExit(f"HATA: {direk} iki kata bölünmüş")
model1_test_sayisi = sum(1 for fotograf in fotograflar if fotograf["model1_testi"] == "evet")
if model1_test_sayisi != len(list(model1_test_klasoru.glob("*/benim_*"))):
    raise SystemExit("HATA: Model 1 test fotoğrafları listeyle uyuşmuyor")

# CSV'yi kaydet
with open(kat_listesi_yolu, "w", newline="", encoding="utf-8") as kat_dosyasi:
    yazici = csv.DictWriter(kat_dosyasi, fieldnames=["dosya", "sinif", "direk", "kat", "model1_testi"])
    yazici.writeheader()
    yazici.writerows(fotograflar)

# Tablo: sınıf x kat (fotoğraf / direk)
print(f"{'sınıf':<26}" + "".join(f"{'kat ' + str(kat):>10}" for kat in kat_numaralari) + f"{'toplam':>10}")
for sinif_adi in siniflar + ["TOPLAM"]:
    satir = [fotograf for fotograf in fotograflar if sinif_adi in (fotograf["sinif"], "TOPLAM")]
    hucreler = []
    for kat in kat_numaralari + [None]:
        secilen = [fotograf for fotograf in satir if kat is None or fotograf["kat"] == kat]
        hucreler.append(f"{len(secilen)} / {len({fotograf['direk'] for fotograf in secilen})}")
    print(f"{sinif_adi:<26}" + "".join(f"{hucre:>10}" for hucre in hucreler))
print(f"\nFotoğraf: {len(fotograflar)}, Model 1 testinde olan: {model1_test_sayisi}")
