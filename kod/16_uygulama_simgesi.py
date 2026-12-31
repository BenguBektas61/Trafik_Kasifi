# Android uygulama simgesini maskotun yüzünden hazırlar (mor zemin).
# Girdi: uygulama/assets/ikon/ikon.png (mor zeminli) ve ikon_on.png (yalnız yüz, saydam).
from pathlib import Path

from PIL import Image

# Klasörler
uygulama_klasoru = Path(__file__).resolve().parent.parent / 'uygulama'
ikon_klasoru = uygulama_klasoru / 'assets' / 'ikon'
res_klasoru = uygulama_klasoru / 'android' / 'app' / 'src' / 'main' / 'res'

duz_simge = Image.open(ikon_klasoru / 'ikon.png').convert('RGBA')
yuz = Image.open(ikon_klasoru / 'ikon_on.png').convert('RGBA')

# Her ekran yoğunluğu için çarpan
yogunluklar = {'mdpi': 1, 'hdpi': 1.5, 'xhdpi': 2, 'xxhdpi': 3, 'xxxhdpi': 4}
for ad, carpan in yogunluklar.items():
    klasor = res_klasoru / f'mipmap-{ad}'
    klasor.mkdir(exist_ok=True)

    # Eski Android için düz simge (48 dp)
    kenar = round(48 * carpan)
    duz_simge.resize((kenar, kenar), Image.LANCZOS).save(klasor / 'ic_launcher.png')

    # Uyarlanabilir simgenin ön katmanı (108 dp); yüz ortadaki güvenli alanda kalır
    tuval = round(108 * carpan)
    yuz_kenari = round(75 * carpan)
    on_katman = Image.new('RGBA', (tuval, tuval), (0, 0, 0, 0))
    kucuk_yuz = yuz.resize((yuz_kenari, yuz_kenari), Image.LANCZOS)
    on_katman.paste(kucuk_yuz, ((tuval - yuz_kenari) // 2, (tuval - yuz_kenari) // 2))
    on_katman.save(klasor / 'ic_launcher_foreground.png')

# Android 8 ve üstü: mor zemin + yüz
(res_klasoru / 'mipmap-anydpi-v26').mkdir(exist_ok=True)
(res_klasoru / 'mipmap-anydpi-v26' / 'ic_launcher.xml').write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
    '    <background android:drawable="@color/ic_launcher_background"/>\n'
    '    <foreground android:drawable="@mipmap/ic_launcher_foreground"/>\n'
    '</adaptive-icon>\n', encoding='utf-8')
(res_klasoru / 'values' / 'ic_launcher_background.xml').write_text(
    '<?xml version="1.0" encoding="utf-8"?>\n'
    '<resources>\n'
    '    <color name="ic_launcher_background">#5B21B6</color>\n'
    '</resources>\n', encoding='utf-8')

print('simge yazıldı:', res_klasoru)
