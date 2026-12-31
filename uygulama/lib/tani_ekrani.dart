// Levhayı Tanı: fotoğraf seç, levhayı çerçeveye oturt, modele sor.
import 'dart:convert';
import 'dart:math';

import 'package:flutter/foundation.dart';
import 'package:flutter/services.dart';
import 'package:flutter_svg/flutter_svg.dart';
import 'package:image/image.dart' as img;
import 'package:image_picker/image_picker.dart';
import 'package:material_ui/material_ui.dart';
import 'package:tflite_flutter/tflite_flutter.dart';

import 'levha_ekrani.dart';
import 'ortak.dart';

const int girdiBoyutu = 224;
const double tanimaEsigi = 0.70;

class TaniEkrani extends StatefulWidget {
  const TaniEkrani({super.key, this.kayipDosya});

  final XFile? kayipDosya; // uygulama yeniden başladıysa kameradan kalan fotoğraf

  @override
  State<TaniEkrani> createState() => _TaniEkraniState();
}

class _TaniEkraniState extends State<TaniEkrani> {
  Uint8List? fotografBaytlari; // ekranda gösterilen dosya
  img.Image? fotograf; // aynı fotoğrafın çözülmüş, döndürülmüş hali
  TransformationController? denetleyici; // kaydırma ve yakınlaştırma
  double cerceveKenari = 0;
  bool mesgul = false;

  @override
  void initState() {
    super.initState();
    if (widget.kayipDosya != null) fotografAc(widget.kayipDosya!);
  }

  // Kameradan veya galeriden fotoğraf al
  Future<void> fotografAl(ImageSource kaynak) async {
    final dosya = await ImagePicker().pickImage(source: kaynak, maxWidth: 2048, maxHeight: 2048);
    if (dosya == null || !mounted) return;
    await fotografAc(dosya);
  }

  // Seçilen dosyayı ekrana getir
  Future<void> fotografAc(XFile dosya) async {
    setState(() => mesgul = true);

    // Fotoğrafı çöz ve EXIF dönüşünü uygula (yoksa telefon fotoğrafı yan durur)
    final baytlar = await dosya.readAsBytes();
    img.Image? cozulen;
    try {
      cozulen = await compute(img.decodeImage, baytlar);
    } catch (hata) {
      debugPrint('Fotoğraf çözülemedi: $hata');
    }
    if (!mounted) return;
    if (cozulen == null) {
      setState(() => mesgul = false);
      ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content: Text('Bu fotoğraf açılamadı.')));
      return;
    }
    setState(() {
      fotografBaytlari = baytlar;
      fotograf = img.bakeOrientation(cozulen!);
      denetleyici = null;
      mesgul = false;
    });
  }

  // Çerçevenin içini kırp, modele sor, sonuç ekranını aç
  Future<void> tani() async {
    setState(() => mesgul = true);
    await Future.delayed(const Duration(milliseconds: 50)); // bekleme simgesi çizilsin

    // Çerçevenin fotoğraf üzerindeki yerini piksele çevir
    final kisaKenar = min(fotograf!.width, fotograf!.height);
    final gosterimOrani = cerceveKenari / kisaKenar;
    final solUstKose = denetleyici!.toScene(Offset.zero);
    final yakinlik = denetleyici!.value.getMaxScaleOnAxis();
    final kirpmaKenari = (cerceveKenari / yakinlik / gosterimOrani).round().clamp(1, kisaKenar);
    final kirpmaX = (solUstKose.dx / gosterimOrani).round().clamp(0, fotograf!.width - kirpmaKenari);
    final kirpmaY = (solUstKose.dy / gosterimOrani).round().clamp(0, fotograf!.height - kirpmaKenari);
    final kirpilan = img.copyCrop(fotograf!, x: kirpmaX, y: kirpmaY, width: kirpmaKenari, height: kirpmaKenari);
    final resim = kirpilan.convert(format: img.Format.uint8, numChannels: 3);

    // 224x224 bilinear boyutlandır (tf.image.resize ile aynı hesap), değerler 0-255 kalır
    final girdi = Float32List(girdiBoyutu * girdiBoyutu * 3);
    var sira = 0;
    for (var hedefY = 0; hedefY < girdiBoyutu; hedefY++) {
      final kaynakY = (hedefY + 0.5) * resim.height / girdiBoyutu - 0.5;
      final ust = max(kaynakY.floor(), 0);
      final alt = min(kaynakY.ceil(), resim.height - 1);
      final dikeyOran = kaynakY - kaynakY.floor();
      for (var hedefX = 0; hedefX < girdiBoyutu; hedefX++) {
        final kaynakX = (hedefX + 0.5) * resim.width / girdiBoyutu - 0.5;
        final sol = max(kaynakX.floor(), 0);
        final sag = min(kaynakX.ceil(), resim.width - 1);
        final yatayOran = kaynakX - kaynakX.floor();
        final solUst = resim.getPixel(sol, ust);
        final sagUst = resim.getPixel(sag, ust);
        final solAlt = resim.getPixel(sol, alt);
        final sagAlt = resim.getPixel(sag, alt);
        for (var kanal = 0; kanal < 3; kanal++) {
          final ustDeger = solUst[kanal] + (sagUst[kanal] - solUst[kanal]) * yatayOran;
          final altDeger = solAlt[kanal] + (sagAlt[kanal] - solAlt[kanal]) * yatayOran;
          girdi[sira++] = ustDeger + (altDeger - ustDeger) * dikeyOran;
        }
      }
    }

    // Modeli, sınıf adlarını ve levha bilgilerini yükle
    final yorumlayici = await Interpreter.fromAsset('assets/model/model_f16.tflite');
    final etiketMetni = await rootBundle.loadString('assets/model/etiketler.txt');
    final etiketler = etiketMetni.trim().split('\n').map((satir) => satir.trim()).toList();
    final levhalar = jsonDecode(await rootBundle.loadString('assets/levhalar.json')) as List;

    // Modeli çalıştır
    final cikti = [List<double>.filled(etiketler.length, 0)];
    yorumlayici.run(girdi.buffer.asUint8List(), cikti);
    yorumlayici.close();

    // En yüksek sınıf "diger" ise veya olasılık eşiğin altındaysa tanınamadı
    final olasiliklar = cikti[0];
    final enYuksek = olasiliklar.reduce(max);
    final sinifSirasi = olasiliklar.indexOf(enYuksek);
    final sinifAdi = etiketler[sinifSirasi];
    final tanindi = sinifAdi != 'diger' && enYuksek >= tanimaEsigi;
    debugPrint(
      'SONUC|${fotograf!.width}x${fotograf!.height}|kirpma $kirpmaX,$kirpmaY,$kirpmaKenari|$sinifAdi|${enYuksek.toStringAsFixed(4)}',
    );

    // Ayrıntılar bölümü için en yüksek 5 tahmin, büyükten küçüğe
    final siraliSiniflar = List.generate(etiketler.length, (numara) => numara)
      ..sort((birinci, ikinci) => olasiliklar[ikinci].compareTo(olasiliklar[birinci]));
    final tahminler = [
      for (final numara in siraliSiniflar.take(5))
        (ad: etiketler[numara] == 'diger' ? 'Diğer levha' : levhalar[numara]['ad'] as String, olasilik: olasiliklar[numara]),
    ];

    if (!mounted) return;
    setState(() => mesgul = false);
    final tekrarDene = await Navigator.push<bool>(
      context,
      MaterialPageRoute(
        builder: (context) => LevhaEkrani(
          baslik: tanindi ? 'Buldum!' : 'Emin değilim',
          // Geri ana ekrana döner
          geriBasinca: () => Navigator.popUntil(context, (yol) => yol.isFirst),
          levha: tanindi ? levhalar[sinifSirasi] as Map<String, dynamic> : null,
          tahminler: tahminler,
        ),
      ),
    );

    // "Tekrar Dene" seçildiyse yeni fotoğraf iste
    if (tekrarDene == true && mounted) {
      setState(() {
        fotograf = null;
        fotografBaytlari = null;
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: Column(
          children: [
            UstBaslik(baslik: fotograf == null ? 'Levhayı Tanı' : 'Levhayı yerleştir', geriBasinca: () => Navigator.pop(context)),
            Expanded(
              child: mesgul
                  ? const Center(child: CircularProgressIndicator(color: sari))
                  : fotograf == null
                  ? fotografSecmeBolumu()
                  : cerceveBolumu(),
            ),
          ],
        ),
      ),
    );
  }

  // Fotoğraf yokken: çek veya galeriden seç
  Widget fotografSecmeBolumu() {
    return Padding(
      padding: const EdgeInsets.all(24),
      child: Column(
        mainAxisAlignment: MainAxisAlignment.center,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          // Üstteki boşluğa maskot
          SvgPicture.asset('assets/maskot.svg', width: 180, height: 210),
          const SizedBox(height: 24),
          const Text(
            'Kaldırımda kal. Levhayı karşıdan ve net çek.',
            textAlign: TextAlign.center,
            style: TextStyle(fontWeight: FontWeight.w700, fontSize: 20, color: Colors.white),
          ),
          const SizedBox(height: 32),
          BuyukDugme(yazi: 'Fotoğraf Çek', simge: Icons.photo_camera_rounded, basinca: () => fotografAl(ImageSource.camera)),
          const SizedBox(height: 16),
          BuyukDugme(
            yazi: 'Galeriden Seç',
            simge: Icons.photo_library_rounded,
            renk: Colors.white,
            golgeRengi: beyazGolge,
            yaziRengi: anaMor,
            basinca: () => fotografAl(ImageSource.gallery),
          ),
        ],
      ),
    );
  }

  // Fotoğraf varken: sabit sarı çerçeve, altında kaydırılan fotoğraf
  Widget cerceveBolumu() {
    return Column(
      children: [
        Expanded(
          child: LayoutBuilder(
            builder: (context, alan) {
              cerceveKenari = min(alan.maxWidth - 40, alan.maxHeight - 24);
              // Fotoğrafın kısa kenarı çerçeveyi tam doldurur
              final gosterimOrani = cerceveKenari / min(fotograf!.width, fotograf!.height);
              final genislik = fotograf!.width * gosterimOrani;
              final yukseklik = fotograf!.height * gosterimOrani;
              // Başlangıçta fotoğraf ortalanmış olsun
              denetleyici ??= TransformationController(
                Matrix4.translationValues((cerceveKenari - genislik) / 2, (cerceveKenari - yukseklik) / 2, 0),
              );

              return ClipRect(
                child: Stack(
                  alignment: Alignment.center,
                  children: [
                    // Fotoğraf: çerçeve her zaman fotoğrafın içinde kalır
                    SizedBox.square(
                      dimension: cerceveKenari,
                      child: InteractiveViewer(
                        key: ObjectKey(denetleyici),
                        transformationController: denetleyici,
                        constrained: false,
                        clipBehavior: Clip.none,
                        minScale: 1,
                        maxScale: 10,
                        child: Image.memory(fotografBaytlari!, width: genislik, height: yukseklik, fit: BoxFit.fill),
                      ),
                    ),
                    // Çerçevenin dışını karart
                    Positioned.fill(
                      child: IgnorePointer(
                        child: OverflowBox(
                          maxWidth: cerceveKenari + 4000,
                          maxHeight: cerceveKenari + 4000,
                          child: Container(
                            width: cerceveKenari + 4000,
                            height: cerceveKenari + 4000,
                            decoration: BoxDecoration(border: Border.all(color: koyuMor.withValues(alpha: 0.7), width: 2000)),
                          ),
                        ),
                      ),
                    ),
                    // Sarı çerçeve
                    IgnorePointer(
                      child: Container(
                        width: cerceveKenari,
                        height: cerceveKenari,
                        decoration: BoxDecoration(border: Border.all(color: sari, width: 5)),
                      ),
                    ),
                  ],
                ),
              );
            },
          ),
        ),
        Padding(
          padding: const EdgeInsets.fromLTRB(24, 14, 24, 16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.stretch,
            children: [
              const Text(
                'Parmağınla kaydır ve büyüt, levha çerçeveyi doldursun.',
                textAlign: TextAlign.center,
                style: TextStyle(fontWeight: FontWeight.w700, fontSize: 17, color: Colors.white),
              ),
              const SizedBox(height: 14),
              BuyukDugme(yazi: 'Tanı', simge: Icons.search_rounded, basinca: tani),
              TextButton(
                onPressed: () => setState(() {
                  fotograf = null;
                  fotografBaytlari = null;
                }),
                child: const Text(
                  'Başka fotoğraf',
                  style: TextStyle(fontWeight: FontWeight.w800, fontSize: 16, color: acikYazi),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}
