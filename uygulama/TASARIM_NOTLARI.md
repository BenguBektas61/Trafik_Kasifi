# Tasarım notları

Kaynak: `tasarim/Trafik Kaşifi.html` (9 ekran, 390×844). Uygulananlar: ana ekran, Levhayı Tanı (seçim, kırpma, sonuç), Levhaları Öğren, Kendini Test Et. Kalanlar: "Nasıl çekilir?" ekranı ve "Dinle" düğmesi. Özel kamera ekranı yapılmayacak.

## Ekranlar

1. **Ana ekran:** "Trafik Kaşifi", "Levhayı çek, ne anlattığını öğren!". Üç düğme: Levhayı Tanı (sarı), Levhaları Öğren (beyaz), Kendini Test Et (yeşil).
2. **Kamera:** ortada sarı köşeli çerçeve, "Levhayı çerçevenin içine al". Geri, "Nasıl çekilir?", yuvarlak çekim düğmesi, "Galeriden Seç".
2a. **Nasıl çekilir?:** Kaldırımda kal, Levhayı ortala, Karşıdan çek, Sabit tut. "Anladım" düğmesi.
3. **Galeriden kırpma:** "Levhayı seç", kaydırılabilir kare çerçeve, "Tamam".
4. **Sonuç, tanındı:** "Buldum!", levha adı, "%94 eminim", kısa açıklama, "İlk 5 tahminim" (çubuklu liste), "Dinle" ve "Tekrar Dene".
5. **Sonuç, tanınamadı:** "Emin değilim", "Tanıyamadım", "Biraz yaklaşıp tekrar çek.", "Şunlara benzettim" (ilk 5), "Tekrar Dene".
6. **Levhaları Öğren:** iki sütunlu kaydırılabilir kart ızgarası (görsel + ad).
7. **Levha detayı:** büyük levha görseli, ad, çocuk diliyle açıklama, "Dinle".
8. **Kendini Test Et:** 5 soru, 3 seçenek, ilerleme çubuğu, doğru/yanlış geri bildirimi, sonuç ekranı ("Tekrar Çöz", "Levhaları Öğren").

## Akış

- Ana → Levhayı Tanı → Nasıl çekilir? → Kamera → Sonuç
- Kamera → Galeriden Seç → Kırpma → Sonuç
- Sonuç → Tekrar Dene (Kamera) veya Geri (Ana)
- Ana → Levhaları Öğren → Levha detayı
- Ana → Kendini Test Et → sonuç → Tekrar Çöz veya Levhaları Öğren

## Renkler

| Renk | Kullanım |
|---|---|
| `#5B21B6` | ana mor (zemin, başlık, bağlantı) |
| `#2A1055` | koyu mor (yazı, kamera zemini) |
| `#6D28D9` / gölge `#43138F` | mor düğme, olasılık çubuğu |
| `#F1EAFF` | açık mor alt panel |
| `#FFC93C` / gölge `#C98A00` | sarı ana düğme, çerçeve |
| `#3DDC84` / gölge `#1F9E58` | yeşil test düğmesi, doğru |
| `#FF5A5F` | yanlış |
| `#DDCFFB`, `#9B74E8`, `#C7B2F2` | çubuk zemini, ikincil çubuk, beyaz düğme gölgesi |
| `#D7141A`, `#0B5CAD` | levha kırmızısı ve mavisi |
| `#FFFFFF` | kartlar, yazı |

## Yazı tipleri ve biçim

- **Baloo 2** (700, 800): başlıklar ve düğmeler. **Nunito** (700, 800): metinler.
- Büyük yuvarlak köşeler (26–36), düğmelerde alta doğru düz gölge (6 px), alt panel üst köşeleri yuvarlak.
- Simgeler ve levha çizimleri HTML içinde satır içi SVG.

## Tasarımda düzeltilecekler (DURUM.md)

- Durak levhasında otobüs çizili, "D" harfi olmalı.
- Öğren bölümünde 10 levha var, 25 olacak.
- Yaya ve Okul Geçidi açıklaması hem üçgene hem mavi kareye uymalı.
- Yazı tipleri internetten geliyor, uygulamanın içine gömülmeli.
- "Dinle" düğmesi internetsiz denenmeli.

## Uygulamadan önce karar verilecekler

- **Kendini Test Et:** tasarımda var, ama DURUM.md "oyunlaştırma yok" diyor. Yapılacak mı?
- **Yazı tipleri:** tasarım dosyasındakiler `woff2`; Flutter `ttf` ister. Baloo 2 ve Nunito'nun `ttf` dosyaları (SIL OFL lisanslı) bir kez indirilecek.
- **Levha görselleri:** tasarımda 25 levhanın hepsi çizili değil. Eksikler için görsel kaynağı seçilecek.
- **"Dinle":** internetsiz çalışması için telefonda Türkçe ses paketi kurulu olmalı; paket henüz eklenmedi.
