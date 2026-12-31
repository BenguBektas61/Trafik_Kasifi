// Ekranların ortak kullandığı renkler ve düğmeler.
import 'package:flutter_svg/flutter_svg.dart';
import 'package:flutter_tts/flutter_tts.dart';
import 'package:material_ui/material_ui.dart';

// Renkler (TASARIM_NOTLARI.md)
const anaMor = Color(0xFF5B21B6);
const koyuMor = Color(0xFF2A1055);
const acikMor = Color(0xFFF1EAFF);
const acikYazi = Color(0xFFEFE6FF);
const sari = Color(0xFFFFC93C);
const sariGolge = Color(0xFFC98A00);
const yesil = Color(0xFF3DDC84);
const yesilGolge = Color(0xFF1F9E58);
const beyazGolge = Color(0xFFC7B2F2);
const kirmizi = Color(0xFFFF5A5F);

// Alt tarafında düz gölgesi olan büyük yuvarlak düğme
class BuyukDugme extends StatelessWidget {
  const BuyukDugme({
    super.key,
    required this.yazi,
    this.simge,
    this.simgeDosyasi,
    this.yaziBoyutu = 22,
    this.kose = 30,
    required this.basinca,
    this.renk = sari,
    this.golgeRengi = sariGolge,
    this.yaziRengi = koyuMor,
    this.yukseklik = 72,
    this.dikey = false,
  });

  final String yazi;
  final IconData? simge; // hazır simge
  final String? simgeDosyasi; // ya da tasarımdaki SVG simge
  final double yaziBoyutu;
  final double kose;
  final VoidCallback? basinca;
  final Color renk;
  final Color golgeRengi;
  final Color yaziRengi;
  final double yukseklik;
  final bool dikey; // simge yazının üstünde mi

  @override
  Widget build(BuildContext context) {
    return Container(
      height: yukseklik,
      margin: const EdgeInsets.only(bottom: 6),
      decoration: BoxDecoration(
        color: renk,
        borderRadius: BorderRadius.circular(kose),
        boxShadow: [BoxShadow(color: golgeRengi, offset: const Offset(0, 6))],
      ),
      child: Material(
        color: Colors.transparent,
        child: InkWell(
          borderRadius: BorderRadius.circular(kose),
          onTap: basinca,
          child: Padding(
            padding: const EdgeInsets.symmetric(horizontal: 8),
            child: FittedBox(
              fit: BoxFit.scaleDown,
              child: Flex(
                direction: dikey ? Axis.vertical : Axis.horizontal,
                children: [
                  if (simgeDosyasi != null)
                    SvgPicture.asset(simgeDosyasi!, width: dikey ? 62 : 34, height: dikey ? 62 : 34)
                  else
                    Icon(simge, color: yaziRengi, size: dikey ? 72 : 30),
                  const SizedBox(width: 12, height: 14),
                  Text(
                    yazi,
                    style: TextStyle(fontFamily: 'Baloo2', fontWeight: FontWeight.w700, fontSize: yaziBoyutu, color: yaziRengi),
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}

// Yan yana "Önceki" ve "Sonraki" düğmeleri; basinca null ise düğme soluk ve pasif
class OncekiSonraki extends StatelessWidget {
  const OncekiSonraki({super.key, required this.onceki, required this.sonraki, this.sonrakiYazi = 'Sonraki'});

  final VoidCallback? onceki;
  final VoidCallback? sonraki;
  final String sonrakiYazi;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: Opacity(
            opacity: onceki == null ? 0.4 : 1,
            child: BuyukDugme(
              yazi: 'Önceki',
              simge: Icons.arrow_back_rounded,
              yukseklik: 50,
              yaziBoyutu: 19,
              renk: Colors.white,
              golgeRengi: beyazGolge,
              yaziRengi: anaMor,
              basinca: onceki,
            ),
          ),
        ),
        const SizedBox(width: 28),
        Expanded(
          child: Opacity(
            opacity: sonraki == null ? 0.4 : 1,
            child: BuyukDugme(yazi: sonrakiYazi, simge: Icons.arrow_forward_rounded, yukseklik: 50, yaziBoyutu: 19, basinca: sonraki),
          ),
        ),
      ],
    );
  }
}

// Telefonun kendi sesi; bütün "Dinle" düğmeleri aynı seslendiriciyi kullanır
final seslendirici = FlutterTts();

// "Dinle" düğmesi: metni Türkçe okur, okurken "Durdur" olur
class DinleDugmesi extends StatefulWidget {
  const DinleDugmesi({super.key, required this.metin});

  final String metin;

  @override
  State<DinleDugmesi> createState() => _DinleDugmesiState();
}

class _DinleDugmesiState extends State<DinleDugmesi> {
  bool okuyor = false;

  // Sayfadan çıkınca veya başka soruya geçince okuma dursun
  @override
  void dispose() {
    if (okuyor) seslendirici.stop();
    super.dispose();
  }

  // Okuma bitti, durduruldu ya da hata verdi: düğme "Dinle"ye dönsün
  void okumaBitti() {
    if (mounted) setState(() => okuyor = false);
  }

  Future<void> basildi() async {
    if (okuyor) {
      await seslendirici.stop();
      okumaBitti();
      return;
    }
    try {
      // İnternetsiz okuyabilmek için Türkçe ses telefonda yüklü olmalı
      if (await seslendirici.isLanguageInstalled('tr-TR') != true) throw 'Türkçe ses yok';
      seslendirici.setCompletionHandler(okumaBitti);
      seslendirici.setCancelHandler(okumaBitti);
      seslendirici.setErrorHandler((hata) => okumaBitti());
      await seslendirici.setLanguage('tr-TR');
      await seslendirici.setSpeechRate(0.4); // çocuk için yavaş (0.5 normal hız)
      if (!mounted) return;
      setState(() => okuyor = true);
      await seslendirici.speak(widget.metin);
    } catch (hata) {
      debugPrint('Sesli okuma yapılamadı: $hata');
      if (!mounted) return;
      setState(() => okuyor = false);
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Sesli okuma için telefonda Türkçe ses yüklü olmalı.')));
    }
  }

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: 180,
      child: BuyukDugme(
        yazi: okuyor ? 'Durdur' : 'Dinle',
        simge: okuyor ? Icons.stop_rounded : Icons.volume_up_rounded,
        yukseklik: 52,
        yaziBoyutu: 20,
        renk: Colors.white,
        golgeRengi: beyazGolge,
        yaziRengi: anaMor,
        basinca: basildi,
      ),
    );
  }
}

// Üstte yuvarlak geri düğmesi ve ekran başlığı
class UstBaslik extends StatelessWidget {
  const UstBaslik({super.key, required this.baslik, required this.geriBasinca});

  final String baslik;
  final VoidCallback geriBasinca;

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(20, 12, 20, 14),
      child: Row(
        children: [
          IconButton(
            tooltip: 'Geri',
            onPressed: geriBasinca,
            icon: const Icon(Icons.arrow_back_rounded, size: 30),
            style: IconButton.styleFrom(backgroundColor: Colors.white, foregroundColor: anaMor, minimumSize: const Size(56, 56)),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Text(
              baslik,
              style: const TextStyle(fontFamily: 'Baloo2', fontWeight: FontWeight.w800, fontSize: 26, color: Colors.white),
            ),
          ),
        ],
      ),
    );
  }
}
