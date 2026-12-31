// Tek levha ekranı: "Tanı" sonucu ve "Levhaları Öğren" detayı aynı düzeni kullanır.
import 'package:flutter_svg/flutter_svg.dart';
import 'package:material_ui/material_ui.dart';

import 'ortak.dart';

class LevhaEkrani extends StatefulWidget {
  const LevhaEkrani({super.key, required this.baslik, this.levha, this.levhalar, this.ilkSira = 0, required this.geriBasinca, this.tahminler});

  final String baslik;
  final Map<String, dynamic>? levha; // "Tanı" sonucu; null ise tanınamadı
  final List? levhalar; // yalnızca "Öğren": arasında geçiş yapılan levhalar
  final int ilkSira; // "Öğren": dokunulan levha
  final VoidCallback geriBasinca;
  final List<({String ad, double olasilik})>? tahminler; // yalnızca "Tanı" sonucunda dolu: Ayrıntılar ve "Tekrar Dene" görünür

  @override
  State<LevhaEkrani> createState() => _LevhaEkraniState();
}

class _LevhaEkraniState extends State<LevhaEkrani> {
  late int sira = widget.ilkSira; // gösterilen levha
  late final sayfaDenetleyici = PageController(initialPage: widget.ilkSira);

  @override
  void dispose() {
    sayfaDenetleyici.dispose();
    super.dispose();
  }

  // Düğmeyle komşu levhaya git
  void sayfayaGit(int hedef) {
    sayfaDenetleyici.animateToPage(hedef, duration: const Duration(milliseconds: 300), curve: Curves.easeInOut);
  }

  @override
  Widget build(BuildContext context) {
    final levhalar = widget.levhalar;

    return Scaffold(
      body: SafeArea(
        bottom: false, // alt panel ekranın en altına kadar insin
        child: Column(
          children: [
            UstBaslik(baslik: widget.baslik, geriBasinca: widget.geriBasinca),
            // Sayaç: 3 / 25
            if (levhalar != null)
              Text(
                '${sira + 1} / ${levhalar.length}',
                style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 18, color: acikYazi),
              ),
            Expanded(
              child: levhalar == null
                  ? levhaSayfasi(widget.levha)
                  : PageView.builder(
                      controller: sayfaDenetleyici,
                      itemCount: levhalar.length,
                      onPageChanged: (yeniSira) {
                        seslendirici.stop(); // başka levhaya geçince okuma dursun
                        setState(() => sira = yeniSira);
                      },
                      itemBuilder: (context, numara) => levhaSayfasi(levhalar[numara] as Map<String, dynamic>),
                    ),
            ),
            // Alt panel: "Tanı"da tekrar dene, "Öğren"de önceki / sonraki
            if (widget.tahminler != null || levhalar != null)
              Container(
                width: double.infinity,
                padding: EdgeInsets.fromLTRB(24, 22, 24, 16 + MediaQuery.paddingOf(context).bottom),
                decoration: BoxDecoration(
                  color: levhalar == null ? acikMor : anaMor, // "Öğren"de düğmeler mor zeminde
                  borderRadius: const BorderRadius.vertical(top: Radius.circular(34)),
                ),
                child: levhalar == null
                    ? BuyukDugme(yazi: 'Tekrar Dene', simge: Icons.refresh_rounded, basinca: () => Navigator.pop(context, true))
                    : OncekiSonraki(
                        onceki: sira > 0 ? () => sayfayaGit(sira - 1) : null,
                        sonraki: sira < levhalar.length - 1 ? () => sayfayaGit(sira + 1) : null,
                      ),
              ),
          ],
        ),
      ),
    );
  }

  // Bir levhanın sayfası: görsel, ad, açıklama
  Widget levhaSayfasi(Map<String, dynamic>? levha) {
    return Center(
      child: SingleChildScrollView(
        padding: const EdgeInsets.symmetric(horizontal: 24),
        child: Column(
          children: [
            // Levha çizimi; tanınamadıysa küçük maskot
            if (levha != null)
              Container(
                width: 220,
                height: 220,
                padding: const EdgeInsets.all(24),
                decoration: BoxDecoration(color: Colors.white, borderRadius: BorderRadius.circular(36)),
                child: Image.asset(levha['gorsel'], filterQuality: FilterQuality.medium),
              )
            else
              SvgPicture.asset('assets/maskot.svg', width: 140, height: 163),
            const SizedBox(height: 20),
            Text(
              levha != null ? levha['ad'] : 'Tanıyamadım',
              textAlign: TextAlign.center,
              style: const TextStyle(fontFamily: 'Baloo2', fontWeight: FontWeight.w800, fontSize: 40, height: 1.05, color: Colors.white),
            ),
            const SizedBox(height: 12),
            Text(
              levha != null ? levha['aciklama'] : 'Bir daha deneyelim! Levhayı çerçeveye tam sığdır, yakından ve net çek.',
              textAlign: TextAlign.center,
              style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 20, height: 1.4, color: Colors.white),
            ),
            // Adı ve açıklamayı sesli oku (yalnızca "Öğren"de)
            if (widget.levhalar != null && levha != null) ...[
              const SizedBox(height: 14),
              DinleDugmesi(metin: '${levha['ad']}. ${levha['aciklama']}'),
            ],
            // Ayrıntılar: modelin en yüksek 5 tahmini, başta kapalı
            if (widget.tahminler != null)
              ExpansionTile(
                title: const Text('Ayrıntılar', style: TextStyle(fontWeight: FontWeight.w800, fontSize: 18, color: acikYazi)),
                iconColor: acikYazi,
                collapsedIconColor: acikYazi,
                shape: const Border(), // açılınca çizgi çıkmasın
                children: [
                  for (final tahmin in widget.tahminler!)
                    Padding(
                      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                      child: Row(
                        children: [
                          Expanded(
                            child: Text(tahmin.ad, style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16, color: Colors.white)),
                          ),
                          // Türkçe yüzde: %97,3
                          Text(
                            '%${(tahmin.olasilik * 100).toStringAsFixed(1).replaceAll('.', ',')}',
                            style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: Colors.white),
                          ),
                        ],
                      ),
                    ),
                ],
              ),
          ],
        ),
      ),
    );
  }
}
