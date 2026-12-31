// Uygulamanın girişi ve ana ekran.
import 'dart:math';

import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';

import 'ogren_ekrani.dart';
import 'ortak.dart';
import 'tani_ekrani.dart';
import 'test_ekrani.dart';

Future<void> main() async {
  // Ekran düzeni dikey tutuluşa göre
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);

  final gezgin = GlobalKey<NavigatorState>();
  runApp(
    MaterialApp(
      title: 'Trafik Kaşifi',
      navigatorKey: gezgin,
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        fontFamily: 'Nunito',
        scaffoldBackgroundColor: anaMor,
        colorScheme: ColorScheme.fromSeed(seedColor: anaMor),
      ),
      home: const AnaEkran(),
    ),
  );

  // Android kamera açıkken uygulamayı kapattıysa çekilen fotoğrafı geri al.
  // Fotoğraf açılıştan birkaç saniye sonra hazır olabildiği için aralıklarla bakılır.
  for (var deneme = 0; deneme < 20; deneme++) {
    final kayipDosya = (await ImagePicker().retrieveLostData()).file;
    if (kayipDosya != null) {
      gezgin.currentState?.push(MaterialPageRoute(builder: (context) => TaniEkrani(kayipDosya: kayipDosya)));
      break;
    }
    await Future.delayed(const Duration(milliseconds: 500));
  }
}

class AnaEkran extends StatelessWidget {
  const AnaEkran({super.key});

  @override
  Widget build(BuildContext context) {
    final olcek = MediaQuery.sizeOf(context).width / 390; // tasarım genişliğine oran

    return AnnotatedRegion(
      value: SystemUiOverlayStyle.light,
      child: Scaffold(
        body: Stack(
          children: [
            // Maskotun arkasındaki iç içe iki daire (tasarım 390 genişliğe göre, merkez y=420)
            for (final (yaricap, renk) in [(186.0, const Color(0xFF6D28D9)), (132.0, const Color(0xFF7F40E6))])
              Positioned(
                left: (195 - yaricap) * olcek,
                top: (420 - yaricap) * olcek,
                width: 2 * yaricap * olcek,
                height: 2 * yaricap * olcek,
                child: DecoratedBox(
                  decoration: BoxDecoration(color: renk, shape: BoxShape.circle),
                ),
              ),
            Column(
              children: [
                // Başlık (tasarımda üstten 52, yazı 48 ve 18)
                SizedBox(height: max(52 * olcek, MediaQuery.paddingOf(context).top + 4)),
                Text(
                  'Trafik Kaşifi',
                  style: TextStyle(
                    fontFamily: 'Baloo2',
                    fontWeight: FontWeight.w800,
                    fontSize: 48 * olcek,
                    height: 1.05,
                    color: Colors.white,
                  ),
                ),
                SizedBox(height: 4 * olcek),
                Padding(
                  padding: const EdgeInsets.symmetric(horizontal: 24),
                  child: Text(
                    'Levhayı çek, ne anlattığını öğren!',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontWeight: FontWeight.w700, fontSize: 18 * olcek, height: 1.35, color: acikYazi),
                  ),
                ),

                // Maskot: ayakları alt panelin biraz arkasında kalır
                Expanded(
                  child: Transform.translate(
                    offset: const Offset(0, 14),
                    child: Align(
                      alignment: Alignment.bottomCenter,
                      child: FittedBox(
                        fit: BoxFit.scaleDown,
                        child: SvgPicture.asset('assets/maskot.svg', width: 300 * olcek, height: 350 * olcek),
                      ),
                    ),
                  ),
                ),

                // Alt panel: üç düğme
                Container(
                  padding: EdgeInsets.fromLTRB(24, 32, 24, max(42 * olcek - 6, MediaQuery.paddingOf(context).bottom + 12)),
                  decoration: const BoxDecoration(
                    color: acikMor,
                    borderRadius: BorderRadius.vertical(top: Radius.circular(36)),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: BuyukDugme(
                              yazi: 'Levhayı Tanı',
                              simgeDosyasi: 'assets/simgeler/kamera.svg',
                              yaziBoyutu: 20,
                              kose: 34,
                              dikey: true,
                              yukseklik: 176 * olcek,
                              basinca: () => Navigator.push(context, MaterialPageRoute(builder: (context) => const TaniEkrani())),
                            ),
                          ),
                          const SizedBox(width: 14),
                          Expanded(
                            child: BuyukDugme(
                              yazi: 'Levhaları Öğren',
                              simgeDosyasi: 'assets/simgeler/kitap.svg',
                              yaziBoyutu: 20,
                              kose: 34,
                              dikey: true,
                              yukseklik: 176 * olcek,
                              renk: Colors.white,
                              golgeRengi: beyazGolge,
                              yaziRengi: anaMor,
                              basinca: () => Navigator.push(context, MaterialPageRoute(builder: (context) => const OgrenEkrani())),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      BuyukDugme(
                        yazi: 'Kendini Test Et',
                        simgeDosyasi: 'assets/simgeler/soru.svg',
                        yukseklik: 72 * olcek,
                        kose: 26,
                        renk: yesil,
                        golgeRengi: yesilGolge,
                        basinca: () => Navigator.push(context, MaterialPageRoute(builder: (context) => const TestEkrani())),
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
