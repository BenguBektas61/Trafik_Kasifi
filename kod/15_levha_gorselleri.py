# Uygulamadaki net levha görsellerini Wikimedia Commons'taki Türkiye levhası SVG'lerinden hazırlar.
# İndirilen resimler veri/1_ham/levha_gorselleri içinde saklanır, ikinci çalıştırmada internet gerekmez.
import csv
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Klasörler
proje_klasoru = Path(__file__).resolve().parent.parent
indirme_klasoru = proje_klasoru / 'veri' / '1_ham' / 'levha_gorselleri'
cikti_klasoru = proje_klasoru / 'uygulama' / 'assets' / 'levhalar'
izgara_yolu = proje_klasoru / 'ekran_goruntuleri' / 'levhalar_izgara.png'
bilgi_yolu = indirme_klasoru / 'bilgi.json'

# Her levhanın Commons'taki dosya adı (Karayolları levha numarasıyla)
commons_dosyalari = {
    '01_dur': 'Turkey road sign TT-2.svg',
    '02_yol_ver': 'Turkey road sign TT-1.svg',
    '03_girisi_olmayan_yol': 'Turkey road sign TT-4.svg',
    '04_tasit_trafigine_kapali': 'Turkey road sign TT-5.svg',
    '05_gecmek_yasak': 'Turkey road sign TT-27.svg',
    '06_soldan_gidiniz': 'Turkey road sign TT-36b.svg',
    '07_hiz_30': 'Turkey road sign TT-29-30.svg',
    '08_hiz_50': 'Turkey road sign TT-29-50.svg',
    '09_yaya_gecidi': 'Turkey road sign B-14a.svg',
    '10_okul_gecidi': 'Turkey road sign B-14b.svg',
    '11_isikli_isaret': 'Turkey road sign T-16.svg',
    '12_yol_calismasi': 'Turkey road sign T-15.svg',
    '13_dikkat': 'Turkey road sign T-20.svg',
    '14_kasisli_yol': 'Turkey road sign T-7.svg',
    '15_kaygan_yol': 'Turkey road sign T-8.svg',
    '16_sola_viraj': 'Turkey road sign T-1b.svg',
    '17_saga_viraj': 'Turkey road sign T-1a.svg',
    '18_ileri_mecburi': 'TR road sign TT-35c.svg',
    '19_ileriden_saga': 'Turkey road sign TT-35g.svg',
    '20_ileriden_sola': 'Turkey road sign TT-35h.svg',
    '21_sagdan_gidiniz': 'Turkey road sign TT-36a.svg',
    '22_ada_etrafindan': 'Turkey road sign TT-37.svg',
    '23_park_yasak': 'Turkey road sign P-1.svg',
    '24_durak': 'Turkey road sign B-22.svg',
    '25_park_yeri': 'Turkey road sign P-3a.svg',
}

# Eksik resim veya bilgi varsa Commons'tan indir
indirme_klasoru.mkdir(parents=True, exist_ok=True)
bilgiler = json.loads(bilgi_yolu.read_text(encoding='utf-8')) if bilgi_yolu.exists() else {}
eksikler = [klasor for klasor in commons_dosyalari
            if klasor not in bilgiler or not (indirme_klasoru / f'{klasor}.png').exists()]
if eksikler:
    basliklar = '|'.join('File:' + commons_dosyalari[klasor] for klasor in eksikler)
    sorgu = urllib.parse.urlencode({'action': 'query', 'format': 'json', 'prop': 'imageinfo',
                                    'iiprop': 'url|extmetadata', 'iiurlwidth': 960, 'titles': basliklar})
    adresler = [('bilgi', 'https://commons.wikimedia.org/w/api.php?' + sorgu)]
    sira = 0
    while sira < len(adresler):
        klasor, adres = adresler[sira]
        # Commons sık isteği reddederse bekleyip yeniden dene
        for deneme in range(8):
            try:
                istek = urllib.request.Request(adres, headers={'User-Agent': 'TrafficSignStudentProject/1.0'})
                veri = urllib.request.urlopen(istek, timeout=30).read()
                break
            except urllib.error.HTTPError as hata:
                time.sleep(int(hata.headers.get('Retry-After') or 0) or 15 * (deneme + 1))
            except OSError:
                time.sleep(5)
        else:
            raise SystemExit('İndirilemedi: ' + adres)
        time.sleep(1.5)
        if klasor == 'bilgi':
            # Her dosyanın resim adresini, sayfasını ve lisansını al
            sayfalar = {sayfa['title'][5:]: sayfa for sayfa in json.loads(veri)['query']['pages'].values()}
            for eksik in eksikler:
                resim_bilgisi = sayfalar[commons_dosyalari[eksik]]['imageinfo'][0]
                ek_bilgi = resim_bilgisi['extmetadata']
                bilgiler[eksik] = {
                    'kaynak': resim_bilgisi['descriptionurl'],
                    'lisans': ek_bilgi.get('LicenseShortName', {}).get('value', ''),
                    'yazar': re.sub('<[^>]+>', '', ek_bilgi.get('Artist', {}).get('value', '')).strip(),
                }
                if not (indirme_klasoru / f'{eksik}.png').exists():
                    adresler.append((eksik, resim_bilgisi['thumburl']))
            # Bilgiyi hemen kaydet: yarıda kalırsa baştan başlamasın
            bilgi_yolu.write_text(json.dumps(bilgiler, ensure_ascii=False, indent=1), encoding='utf-8')
        else:
            (indirme_klasoru / f'{klasor}.png').write_bytes(veri)
            print('indirildi:', klasor, flush=True)
        sira += 1

# 512x512 saydam zemine ortalayıp uygulamaya yaz
for klasor in commons_dosyalari:
    resim = Image.open(indirme_klasoru / f'{klasor}.png').convert('RGBA')
    oran = 512 / max(resim.size)
    resim = resim.resize((round(resim.width * oran), round(resim.height * oran)), Image.LANCZOS)
    kare = Image.new('RGBA', (512, 512), (0, 0, 0, 0))
    kare.paste(resim, ((512 - resim.width) // 2, (512 - resim.height) // 2))
    kare.save(cikti_klasoru / f'{klasor}.png', optimize=True)

# Kaynak ve lisans listesi
with open(cikti_klasoru / 'kaynaklar.csv', 'w', newline='', encoding='utf-8') as dosya:
    yazici = csv.writer(dosya)
    yazici.writerow(['dosya', 'commons_dosyasi', 'kaynak', 'lisans', 'yazar'])
    for klasor, commons_adi in commons_dosyalari.items():
        bilgi = bilgiler[klasor]
        yazici.writerow([f'{klasor}.png', commons_adi, bilgi['kaynak'], bilgi['lisans'], bilgi['yazar']])

# Kontrol resmi: 5x5 ızgara, altında levha adı
levhalar = json.loads((proje_klasoru / 'uygulama' / 'assets' / 'levhalar.json').read_text(encoding='utf-8'))
yazi_tipi = ImageFont.truetype(str(proje_klasoru / 'uygulama' / 'assets' / 'fonts' / 'Nunito-800.ttf'), 17)
izgara = Image.new('RGB', (5 * 260, 5 * 290), (221, 207, 251))
cizim = ImageDraw.Draw(izgara)
for sira, levha in enumerate(levhalar):
    sol, ust = (sira % 5) * 260, (sira // 5) * 290
    kucuk = Image.open(cikti_klasoru / f"{levha['klasor']}.png").resize((220, 220), Image.LANCZOS)
    izgara.paste(kucuk, (sol + 20, ust + 20), kucuk)
    cizim.text((sol + 130, ust + 265), levha['ad'], font=yazi_tipi, fill=(42, 16, 85), anchor='mm')
izgara_yolu.parent.mkdir(exist_ok=True)
izgara.save(izgara_yolu)

print(len(commons_dosyalari), 'görsel yazıldı:', cikti_klasoru)
print('lisanslar:', sorted({bilgi['lisans'] for bilgi in bilgiler.values()}))
