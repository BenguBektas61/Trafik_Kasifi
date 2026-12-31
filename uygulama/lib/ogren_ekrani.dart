// Levhaları Öğren: 25 levhanın iki sütunlu ızgarası, dokununca levha ekranı.
import 'dart:convert';

import 'package:flutter/services.dart';
import 'package:material_ui/material_ui.dart';

import 'levha_ekrani.dart';
import 'ortak.dart';

class OgrenEkrani extends StatelessWidget {
  const OgrenEkrani({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            UstBaslik(baslik: 'Levhaları Öğren', geriBasinca: () => Navigator.pop(context)),
            Expanded(
              child: Container(
                clipBehavior: Clip.antiAlias,
                decoration: const BoxDecoration(
                  color: acikMor,
                  borderRadius: BorderRadius.vertical(top: Radius.circular(34)),
                ),
                // Levha bilgileri levhalar.json'dan okunur
                child: FutureBuilder(
                  future: rootBundle.loadString('assets/levhalar.json'),
                  builder: (context, okunan) {
                    if (!okunan.hasData) return const SizedBox.expand();
                    final levhalar = jsonDecode(okunan.data!) as List;

                    return GridView.count(
                      crossAxisCount: 2,
                      mainAxisSpacing: 16,
                      crossAxisSpacing: 16,
                      childAspectRatio: 0.92,
                      padding: EdgeInsets.fromLTRB(18, 22, 18, 30 + MediaQuery.paddingOf(context).bottom),
                      children: [
                        for (final (sira, levha) in levhalar.indexed)
                          // Kart: üstte çizim, altta ad
                          Material(
                            color: Colors.white,
                            borderRadius: BorderRadius.circular(26),
                            clipBehavior: Clip.antiAlias,
                            child: InkWell(
                              onTap: () => Navigator.push(
                                context,
                                MaterialPageRoute(
                                  builder: (context) => LevhaEkrani(
                                    baslik: 'Levhaları Öğren',
                                    levhalar: levhalar,
                                    ilkSira: sira,
                                    geriBasinca: () => Navigator.pop(context),
                                  ),
                                ),
                              ),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.stretch,
                                children: [
                                  Expanded(
                                    child: Padding(
                                      padding: const EdgeInsets.all(16),
                                      child: Image.asset(levha['gorsel'], filterQuality: FilterQuality.medium),
                                    ),
                                  ),
                                  Container(
                                    height: 58,
                                    alignment: Alignment.center,
                                    padding: const EdgeInsets.symmetric(horizontal: 8),
                                    color: anaMor.withValues(alpha: 0.18),
                                    child: Text(
                                      levha['ad'],
                                      textAlign: TextAlign.center,
                                      maxLines: 2,
                                      style: const TextStyle(fontWeight: FontWeight.w800, fontSize: 16, height: 1.15, color: koyuMor),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                      ],
                    );
                  },
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
