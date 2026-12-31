# Trafik Kâşifi

Çocukların gösterdiği trafik levhasını tanıyan bir görüntü sınıflandırma projesi. 25 levhayı tanır; bunların dışındaki levhalar için "diger" sınıfı ("Tanıyamadım") vardır. Veri; Türk levha çizimleri, Alman GTSRB fotoğrafları, internet fotoğrafları ve kendi çektiğim fotoğraflardan oluşur.

## Veri seti

Veri dosyaları boyut nedeniyle depoya eklenmedi.

- Türk trafik levhası çizimleri: https://www.kaggle.com/datasets/erdicem/traffic-sign-images-from-turkey
- GTSRB (Alman trafik levhaları): https://www.kaggle.com/datasets/meowmeowmeowmeowmeow/gtsrb-german-traffic-sign
- Wikimedia Commons fotoğrafları
- Kendi çektiğim fotoğraflar

25 levha + "diger" sınıfı; eğitim 16.239, doğrulama 273, test 328 resim.

Uygulamadaki levha görselleri: Wikimedia Commons, CC BY-SA 4.0 (ayrıntı: `uygulama/assets/levhalar/kaynaklar.csv`).

## Klasörler

```
Trafik_Kasifi/
├── README.md               bu dosya
├── CLAUDE.md               yapay zekâ yardımcısı için proje kuralları
├── DURUM.md                projenin son durumu
├── veri_son.zip            eğitime hazır veri seti (Colab'a yüklenir)
├── tasarim/                uygulama tasarımı
├── kod/                    veri hazırlama kodları ve eğitim not defteri
└── veri/
    ├── 1_ham/              dokunulmaz orijinaller (zip'ler, telefon çekimleri, Wikimedia, elle verilen kararlar)
    ├── 2_temiz/            kaynak başına hazır resimler
    ├── 3_son/              egitim / dogrulama / test
    └── kontrol_gorselleri/ sonuçları gözle kontrol etmek için görseller
```

## Kodların çalışma sırası

| Kod | Ne yapar |
|---|---|
| 01_turk_verisini_temizle.py | Türk çizimlerinden 25 levhanın orijinallerini ayırır |
| 02_kendi_verimi_hazirla.py | Telefon fotoğraf ve videolarından kare çıkarır |
| 03_kendi_levhalarimi_kirp.py | Karelerden levhaları kırpar |
| 04_wikimedia_indir.py | Wikimedia'dan levha fotoğrafı indirir |
| 05_internet_levhalarini_kirp.py | İnternet fotoğraflarından levhaları kırpar |
| 06_gtsrb_sec.py | GTSRB'den 22 levhanın fotoğraflarını seçer |
| 07_egitim_test_ayir.py | Kendi ve internet resimlerini eğitim / teste ayırır |
| 08_gtsrb_ayir.py | GTSRB'yi eğitim / doğrulama / teste ayırır |
| 09_diger_hazirla.py | "diger" sınıfını hazırlar |
| 10_turk_cogalt.py | Çizimlerden eğitim resmi çoğaltır |
| 11_modeli_egit.ipynb | Modeli Colab'da eğitir |
| 12_katlari_ayir.py | Kendi fotoğraflarını direk bazında 3 kata ayırır (`veri/kat_listesi.csv`) |
| 13_capraz_dogrulama.ipynb | Colab'da 3 katlı çapraz doğrulama yapar ve son modeli eğitir (`veri_son.zip` ve `kat_listesi.csv` Drive'a yüklenir) |

Veri setini yeniden kurmak için yalnızca `python kod/veri_setini_kur.py` çalıştırılır (07 → 08 → 09 → 10).

## Önemli: 01–06 tekrar çalıştırılmaz

Bu kodlar veri hazırlığında bir kez çalıştırıldı.

- **01** elle çıkarılan 2 çizimi geri getirir.
- **02** ve **03** veriyi bozar; 03'ün ihtiyaç duyduğu kareler artık yok ve çalışırsa `veri/2_temiz/benim` silinir. 01, 02 ve 03'te tekrar çalıştırma koruması vardır.
- **04, 05, 06** internetten indirilen ve elle seçilen verinin üzerine yazar.
