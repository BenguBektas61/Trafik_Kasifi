// Kendini Test Et: 10 soru, her soruda bir levha çizimi ve 3 şık. Model kullanmaz, puan kaydetmez.
import 'dart:convert';
import 'dart:math';

import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:material_ui/material_ui.dart';

import 'ortak.dart';

const int soruSayisi = 10;

class TestEkrani extends StatefulWidget {
  const TestEkrani({super.key});

  @override
  State<TestEkrani> createState() => _TestEkraniState();
}

class _TestEkraniState extends State<TestEkrani> {
  List levhalar = [];
  List sorulanlar = []; // bu testte sorulacak levhalar (tekrarsız)
  List<List<String>> soruSiklari = []; // her sorunun 3 şıkkı
  List<String?> cevaplar = []; // her soruda seçilen şık; null ise cevaplanmadı
  int soruSirasi = 0;
  int dogruSayisi = 0;

  @override
  void initState() {
    super.initState();
    testiBaslat();
  }

  // Levhaları karıştır, ilk 10 tanesini sor
  Future<void> testiBaslat() async {
    final okunan = jsonDecode(await rootBundle.loadString('assets/levhalar.json')) as List;
    if (!mounted) return;
    setState(() {
      levhalar = okunan;
      sorulanlar = (List.of(okunan)..shuffle()).take(soruSayisi).toList();
      soruSirasi = 0;
      dogruSayisi = 0;
      // Şıklar baştan hazırlanır, geri dönünce aynı kalır
      soruSiklari = [for (final levha in sorulanlar) siklariHazirla(levha['ad'] as String)];
      cevaplar = List.filled(sorulanlar.length, null);
    });
  }

  // 1 doğru ad + 2 farklı rastgele ad, karışık sırada
  List<String> siklariHazirla(String dogruAd) {
    final digerAdlar = [
      for (final levha in levhalar)
        if (levha['ad'] != dogruAd) levha['ad'] as String,
    ]..shuffle(Random());
    return [dogruAd, digerAdlar[0], digerAdlar[1]]..shuffle();
  }

  // Cevabı kaydet
  void cevapla(String sik) {
    setState(() {
      cevaplar[soruSirasi] = sik;
      if (sik == sorulanlar[soruSirasi]['ad']) dogruSayisi++;
    });
  }

  @override
  Widget build(BuildContext context) {
    final soruda = soruSirasi < sorulanlar.length; // test sürüyor

    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            UstBaslik(baslik: 'Kendini Test Et', geriBasinca: () => Navigator.pop(context)),
            Expanded(
              child: Container(
                width: double.infinity,
                // Soru ekranında alt boşluk az: düğmeler kartın altında, mor zeminde
                padding: EdgeInsets.fromLTRB(20, soruda ? 14 : 20, 20, soruda ? 10 : 22 + MediaQuery.paddingOf(context).bottom),
                decoration: BoxDecoration(
                  color: acikMor,
                  borderRadius: soruda
                      ? BorderRadius.circular(34)
                      : const BorderRadius.vertical(top: Radius.circular(34)),
                ),
                child: sorulanlar.isEmpty
                    ? const SizedBox()
                    : soruda
                    ? soruBolumu()
                    : bitisBolumu(),
              ),
            ),
            // Altta sabit: önceki / sonraki (son soruda "Bitir")
            if (soruda)
              Padding(
                padding: EdgeInsets.fromLTRB(24, 10, 24, 6 + MediaQuery.paddingOf(context).bottom),
                child: OncekiSonraki(
                  onceki: soruSirasi > 0 ? () => setState(() => soruSirasi--) : null,
                  sonraki: cevaplar[soruSirasi] != null ? () => setState(() => soruSirasi++) : null,
                  sonrakiYazi: soruSirasi == sorulanlar.length - 1 ? 'Bitir' : 'Sonraki',
                ),
              ),
          ],
        ),
      ),
    );
  }

  // Soru, şıklar ve cevaptan sonra geri bildirim
  Widget soruBolumu() {
    final levha = sorulanlar[soruSirasi];
    final dogruAd = levha['ad'] as String;
    final secilen = cevaplar[soruSirasi];
    final cevaplandi = secilen != null;
    final bildi = secilen == dogruAd;

    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        // Kaçıncı soru ve ilerleme çubuğu
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Text(
              'Soru ${soruSirasi + 1} / ${sorulanlar.length}',
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: anaMor),
            ),
            Text(
              '$dogruSayisi doğru',
              style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 15, color: anaMor),
            ),
          ],
        ),
        const SizedBox(height: 8),
        LinearProgressIndicator(
          value: (soruSirasi + (cevaplandi ? 1 : 0)) / sorulanlar.length,
          minHeight: 10,
          borderRadius: BorderRadius.circular(5),
          color: anaMor,
          backgroundColor: const Color(0xFFDDCFFB),
        ),
        const SizedBox(height: 12),

        Expanded(
          // Küçük ekranda taşmasın diye kaydırılabilir
          child: SingleChildScrollView(
            key: ValueKey(soruSirasi), // yeni soru en üstten başlasın
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Container(
                  height: 132,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(28)),
                  child: Image.asset(levha['gorsel'], filterQuality: FilterQuality.medium),
                ),
                const SizedBox(height: 8),
                const Text(
                  'Bu levha ne anlatıyor?',
                  textAlign: TextAlign.center,
                  style: TextStyle(fontFamily: 'Baloo2', fontWeight: FontWeight.w800, fontSize: 22, color: koyuMor),
                ),
                const SizedBox(height: 8),

                // Şıklar: cevaptan sonra doğru olan yeşil, yanlış seçilen kırmızı
                for (final sik in soruSiklari[soruSirasi])
                  Container(
                    margin: const EdgeInsets.only(bottom: 10),
                    decoration: BoxDecoration(
                      borderRadius: BorderRadius.circular(20),
                      boxShadow: [
                        BoxShadow(
                          color: cevaplandi && sik == dogruAd
                              ? yesil
                              : sik == secilen
                              ? kirmizi
                              : const Color(0xFFDDCFFB),
                          offset: const Offset(0, 5),
                        ),
                      ],
                    ),
                    child: Material(
                      color: cevaplandi && sik == dogruAd
                          ? const Color(0xFFB8F2CF)
                          : sik == secilen
                          ? const Color(0xFFFFC7C9)
                          : Colors.white,
                      borderRadius: BorderRadius.circular(20),
                      child: InkWell(
                        borderRadius: BorderRadius.circular(20),
                        onTap: cevaplandi ? null : () => cevapla(sik),
                        child: Container(
                          constraints: const BoxConstraints(minHeight: 48),
                          padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 8),
                          child: Row(
                            children: [
                              Expanded(
                                child: Text(
                                  sik,
                                  style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18, color: koyuMor),
                                ),
                              ),
                              if (cevaplandi && sik == dogruAd) const Icon(Icons.check_rounded, color: koyuMor, size: 28),
                              if (sik == secilen && sik != dogruAd) const Icon(Icons.close_rounded, color: koyuMor, size: 28),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ),

                // Geri bildirim ve levhanın açıklaması
                if (cevaplandi)
                  Container(
                    padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
                    decoration: BoxDecoration(
                      color: bildi ? const Color(0xFFDDF7E8) : const Color(0xFFFFE3E3),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.stretch,
                      children: [
                        Text(
                          bildi ? 'Doğru!' : 'Doğru cevap: $dogruAd',
                          style: TextStyle(
                            fontWeight: FontWeight.w800,
                            fontSize: 17,
                            color: bildi ? const Color(0xFF0F5A2E) : const Color(0xFF8A1C1C),
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          levha['aciklama'],
                          style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15, height: 1.3, color: koyuMor),
                        ),
                      ],
                    ),
                  ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  // Son ekran: doğru sayısı, maskot ve iki düğme
  Widget bitisBolumu() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Expanded(
          child: Center(
            child: SingleChildScrollView(
              child: Column(
                children: [
                  SvgPicture.asset('assets/maskot.svg', width: 200, height: 233),
                  const SizedBox(height: 16),
                  const Text(
                    'Test bitti!',
                    style: TextStyle(fontFamily: 'Baloo2', fontWeight: FontWeight.w800, fontSize: 34, color: anaMor),
                  ),
                  Text(
                    '${sorulanlar.length} sorudan $dogruSayisi doğru',
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 22, color: koyuMor),
                  ),
                ],
              ),
            ),
          ),
        ),
        BuyukDugme(yazi: 'Tekrar Oyna', simge: Icons.refresh_rounded, basinca: testiBaslat),
        const SizedBox(height: 10),
        BuyukDugme(
          yazi: 'Ana Sayfa',
          simge: Icons.home_rounded,
          renk: Colors.white,
          golgeRengi: beyazGolge,
          yaziRengi: anaMor,
          basinca: () => Navigator.popUntil(context, (yol) => yol.isFirst),
        ),
      ],
    );
  }
}
