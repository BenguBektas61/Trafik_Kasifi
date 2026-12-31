# Colab'a tek hücre olarak yapıştırılır (önce a ve b hücreleri çalışmış olmalı).
# Kayıtlı Model 2'yi test eder; eğitim yapmaz, Drive'a bir şey yazmaz.
from pathlib import Path

import numpy as np
import tensorflow as tf

# Kayıtlı modeli ve sınıf listesini Drive'dan oku
model_klasoru = drive_klasoru / "cikti_model2"
model = tf.keras.models.load_model(model_klasoru / "model.keras", compile=False)
sinif_adlari = (model_klasoru / "etiketler.txt").read_text(encoding="utf-8").split()
diger_numarasi = sinif_adlari.index("diger")
if len(sinif_adlari) != model.output_shape[-1]:
    raise SystemExit("etiketler.txt ile modelin sınıf sayısı uyuşmuyor")

# Testte resmi olmayan sınıflar için boş klasör olsun (etiket numaraları kaymasın)
for sinif_adi in sinif_adlari:
    (veri_klasoru / "test" / sinif_adi).mkdir(parents=True, exist_ok=True)

# Test verisini e hücresindeki ayarlarla yükle
test_seti = tf.keras.utils.image_dataset_from_directory(
    veri_klasoru / "test",
    class_names=sinif_adlari,
    image_size=(224, 224),
    batch_size=32,
    seed=42,
    shuffle=False,
)
dosya_adlari = [Path(yol).name for yol in test_seti.file_paths]
test_resimleri = np.concatenate([resimler.numpy() for resimler, _ in test_seti])
test_gercek = np.concatenate([etiketler.numpy() for _, etiketler in test_seti])

# Yalnızca gtsrb_ ve gtsrbdiger_ dosyaları kalsın
gtsrb_secimi = np.array([ad.startswith(("gtsrb_", "gtsrbdiger_")) for ad in dosya_adlari])
dosya_adlari = [ad for ad, secildi in zip(dosya_adlari, gtsrb_secimi) if secildi]
test_resimleri = test_resimleri[gtsrb_secimi]
test_gercek = test_gercek[gtsrb_secimi]

# Tahmin: eşiğin altındaki sonuç "diger" sayılır
test_olasiliklari = model.predict(test_resimleri, batch_size=32)
test_tahmin = test_olasiliklari.argmax(axis=1)
esikli_tahmin = np.where(test_olasiliklari.max(axis=1) < esik, diger_numarasi, test_tahmin)

# Sonuç tablosu, yanında Model 1'in değerleri
model1_degerleri = {"gtsrb_": ("0.906", "0.875"), "gtsrbdiger_": ("0.778", "0.825"), "": ("-", "-")}
print(f"\nEşik: {esik}")
print(f"{'kaynak':<12}{'resim':>7}{'eşiksiz':>10}{'Model 1':>10}{'eşikli':>10}{'Model 1':>10}")
for kaynak, (model1_esiksiz, model1_esikli) in model1_degerleri.items():
    secim = np.array([ad.startswith(kaynak) for ad in dosya_adlari])
    print(f"{kaynak.rstrip('_') or 'TOPLAM':<12}{secim.sum():>7}"
          f"{(test_tahmin == test_gercek)[secim].mean():>10.3f}{model1_esiksiz:>10}"
          f"{(esikli_tahmin == test_gercek)[secim].mean():>10.3f}{model1_esikli:>10}")

# TFLite, 10 test resminde Keras ile aynı tahmini veriyor mu
print()
secilen_siralar = np.linspace(0, len(test_resimleri) - 1, 10).astype(int)
for dosya_adi in ["model.tflite", "model_f16.tflite"]:
    yorumlayici = tf.lite.Interpreter(model_path=str(model_klasoru / dosya_adi))
    yorumlayici.allocate_tensors()
    girdi_numarasi = yorumlayici.get_input_details()[0]["index"]
    cikis_numarasi = yorumlayici.get_output_details()[0]["index"]
    ayni_sayisi = 0
    for sira in secilen_siralar:
        yorumlayici.set_tensor(girdi_numarasi, test_resimleri[sira:sira + 1].astype(np.float32))
        yorumlayici.invoke()
        ayni_sayisi += int(yorumlayici.get_tensor(cikis_numarasi).argmax() == test_tahmin[sira])
    print(f"{dosya_adi}: {ayni_sayisi}/10 tahmin Keras ile aynı")
