import csv
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

# Klasör yolları (bu dosyanın bulunduğu klasöre göre)
proje_klasoru = Path(__file__).resolve().parent.parent
veri_klasoru = proje_klasoru / "veri" / "1_ham"
eski_internet_klasoru = veri_klasoru / "wikimedia_kucuk"
buyuk_klasor = veri_klasoru / "wikimedia"
buyuk_klasor.mkdir(exist_ok=True)

api_adresi = "https://commons.wikimedia.org/w/api.php"
kimlik_basligi = {"User-Agent": "WikimediaIndirici/1.0 (egitim amacli levha resmi indirme)"}
genislik_siniri = 1280
kategori_basina_en_fazla = 40
kabul_edilen_turler = ("image/jpeg", "image/png", "image/webp")  # svg ve çizimler alınmaz

# Wikimedia'dan indirilecek levhalar ve kategorileri (24_durak Wikimedia'dan değil, atlanır)
kategoriler = {
    "23_park_yasak": ["Category:Zeichen 286"],
    "09_yaya_gecidi": ["Category:Zeichen 350"],
    "01_dur": ["Category:Red octagonal stop signs by inscription – DUR"],
    "25_park_yeri": ["Category:Photographs of parking road signs", "Category:Zeichen 314"],
}

bulunamayanlar = []
indirilemeyenler = []
son_istek_zamani = 0.0

# Aday listesi: levha -> {dosya başlığı: kaynak}
adaylar = {levha: {} for levha in kategoriler}

# 1) Eski internet klasöründeki dosya adlarından asıl Wikimedia adını bul
for levha in kategoriler:
    levha_klasoru = eski_internet_klasoru / levha
    if not levha_klasoru.exists():
        bulunamayanlar.append(f"klasör yok: {levha_klasoru.name}")
        continue
    for dosya in sorted(levha_klasoru.iterdir()):
        asil_ad = dosya.name
        if asil_ad.startswith("250px-"):
            asil_ad = asil_ad[len("250px-"):]
        if asil_ad.lower().endswith(".webp") and ".svg" not in asil_ad.lower():
            pass  # jpg adı .webp ile bitmiyorsa dokunma
        if asil_ad.lower().endswith(".svg.webp"):
            asil_ad = asil_ad[: -len(".webp")]  # asıl dosya svg çizim, aşağıda elenecek
        adaylar[levha]["File:" + asil_ad.replace("_", " ")] = "eski klasör"

# 2) Kategorilerden aday ekle (kategori başına en fazla 40 dosya)
for levha, kategori_listesi in kategoriler.items():
    for kategori in kategori_listesi:
        sorgu = {"action": "query", "format": "json", "list": "categorymembers", "cmtitle": kategori,
                 "cmtype": "file", "cmlimit": kategori_basina_en_fazla}
        bekleme = 1.0 - (time.time() - son_istek_zamani)
        if bekleme > 0:
            time.sleep(bekleme)
        son_istek_zamani = time.time()
        istek = urllib.request.Request(api_adresi + "?" + urllib.parse.urlencode(sorgu), headers=kimlik_basligi)
        cevap = json.load(urllib.request.urlopen(istek, timeout=60))
        uyeler = cevap.get("query", {}).get("categorymembers", [])
        if not uyeler:
            bulunamayanlar.append(f"kategori bulunamadı veya boş: {kategori}")
        for uye in uyeler:
            adaylar[levha].setdefault(uye["title"], kategori)
        print(f"{kategori}: {len(uyeler)} dosya")

# 3) Daha önce indirilenleri oku (tekrar indirmemek için)
kaynak_yolu = buyuk_klasor / "kaynaklar.csv"
kaynak_satirlari = []
if kaynak_yolu.exists():
    with open(kaynak_yolu, encoding="utf-8-sig") as kaynak_dosyasi:
        kaynak_satirlari = list(csv.DictReader(kaynak_dosyasi))
kayitli_dosyalar = {(satir["levha"], satir["dosya_adi"]) for satir in kaynak_satirlari}

# 4) Her aday için bilgi sorgula ve indir
for levha, baslik_sozlugu in adaylar.items():
    levha_klasoru = buyuk_klasor / levha
    levha_klasoru.mkdir(exist_ok=True)
    basliklar = list(baslik_sozlugu)
    for baslangic in range(0, len(basliklar), 40):
        grup = basliklar[baslangic: baslangic + 40]
        sorgu = {"action": "query", "format": "json", "titles": "|".join(grup), "prop": "imageinfo",
                 "iiprop": "url|size|mime|extmetadata", "iiurlwidth": genislik_siniri}
        bekleme = 1.0 - (time.time() - son_istek_zamani)
        if bekleme > 0:
            time.sleep(bekleme)
        son_istek_zamani = time.time()
        istek = urllib.request.Request(api_adresi + "?" + urllib.parse.urlencode(sorgu), headers=kimlik_basligi)
        cevap = json.load(urllib.request.urlopen(istek, timeout=60))
        sayfalar = cevap.get("query", {}).get("pages", {})
        bulunan_basliklar = set()
        for sayfa in sayfalar.values():
            bulunan_basliklar.add(sayfa["title"])
            if "imageinfo" not in sayfa:
                bulunamayanlar.append(f"{levha}: Wikimedia'da bulunamadı: {sayfa['title']}")
                continue
            bilgi = sayfa["imageinfo"][0]
            if bilgi["mime"] not in kabul_edilen_turler:
                continue  # svg ve diğer türler alınmaz
            dosya_adi = re.sub(r'[<>:"/\\|?*]', "_", sayfa["title"][len("File:"):]).replace(" ", "_")
            if (levha, dosya_adi) in kayitli_dosyalar and (levha_klasoru / dosya_adi).exists():
                continue  # zaten inmiş
            # Asıl genişlik sınırın altındaysa asıl dosyayı al, değilse 1280 piksellik sürümü
            if bilgi["width"] <= genislik_siniri:
                indirme_adresi = bilgi["url"]
            else:
                indirme_adresi = bilgi["thumburl"]
            ek_bilgi = bilgi.get("extmetadata", {})
            cekan_kisi = html.unescape(re.sub(r"<[^>]+>", "", ek_bilgi.get("Artist", {}).get("value", ""))).strip()
            lisans = ek_bilgi.get("LicenseShortName", {}).get("value", "")
            bekleme = 1.0 - (time.time() - son_istek_zamani)
            if bekleme > 0:
                time.sleep(bekleme)
            son_istek_zamani = time.time()
            try:
                indirme_istegi = urllib.request.Request(indirme_adresi, headers=kimlik_basligi)
                icerik = urllib.request.urlopen(indirme_istegi, timeout=120).read()
            except Exception as hata:
                indirilemeyenler.append(f"{levha}: {dosya_adi}: {hata}")
                continue
            (levha_klasoru / dosya_adi).write_bytes(icerik)
            kaynak_satirlari.append({"levha": levha, "dosya_adi": dosya_adi, "sayfa_linki": bilgi["descriptionurl"],
                                     "ceken_kisi": cekan_kisi, "lisans": lisans})
            print("indi:", levha, dosya_adi.encode("ascii", "replace").decode())
        for baslik in grup:
            if baslik not in bulunan_basliklar and baslik.replace("_", " ") not in bulunan_basliklar:
                pass  # API başlıkları normalize ediyor; bulunamayanlar yukarıda "missing" ile yakalanır

    # Her levhadan sonra kaynak listesini kaydet (yarıda kesilirse kayıp olmasın)
    with open(kaynak_yolu, "w", newline="", encoding="utf-8-sig") as kaynak_dosyasi:
        yazici = csv.DictWriter(kaynak_dosyasi, fieldnames=["levha", "dosya_adi", "sayfa_linki", "ceken_kisi", "lisans"])
        yazici.writeheader()
        yazici.writerows(kaynak_satirlari)

# 5) Sorunları yaz
print("\nBulunamayanlar:", *bulunamayanlar, sep="\n  ")
print("\nİndirilemeyenler:", *indirilemeyenler, sep="\n  ")
