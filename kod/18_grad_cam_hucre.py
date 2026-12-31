# Colab hücresi: Model 1 için Grad-CAM (kendi test fotoğraflarımda modelin nereye baktığı)
import zipfile
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from google.colab import drive

# Drive'ı bağla, veriyi aç
drive.mount("/content/drive")
drive_klasoru = Path("/content/drive/MyDrive/Trafik_Kasifi")
veri_klasoru = Path("/content/veri")
with zipfile.ZipFile(drive_klasoru / "veri_son.zip") as zip_arsivi:
    zip_arsivi.extractall(veri_klasoru)

# Kayıtlı modeli ve sınıf adlarını yükle
model = tf.keras.models.load_model(drive_klasoru / "cikti" / "model.keras")
sinif_adlari = (drive_klasoru / "cikti" / "etiketler.txt").read_text(encoding="utf-8").split()

# Modelin parçalarını bul
taban_model = [katman for katman in model.layers if isinstance(katman, tf.keras.Model)][0]
olcekleme = [katman for katman in model.layers if isinstance(katman, tf.keras.layers.Rescaling)][0]
havuzlama = [katman for katman in model.layers if isinstance(katman, tf.keras.layers.GlobalAveragePooling2D)][0]
siniflandirici = [katman for katman in model.layers if isinstance(katman, tf.keras.layers.Dense)][0]

# Kendi test fotoğraflarımın her biri için tahmin ve ısı haritası çıkar
dogrular = []
yanlislar = []
for dosya_yolu in sorted((veri_klasoru / "test").glob("*/benim_*")):
    resim = tf.keras.utils.img_to_array(tf.keras.utils.load_img(dosya_yolu))
    resim = tf.image.resize(resim, (224, 224)).numpy()

    # Son evrişim çıktısının, tahmin edilen sınıfa katkısını (gradyanını) hesapla
    with tf.GradientTape() as kayit:
        ozellik_haritasi = taban_model(olcekleme(resim[np.newaxis]), training=False)
        kayit.watch(ozellik_haritasi)
        olasiliklar = siniflandirici(havuzlama(ozellik_haritasi))
        tahmin_numarasi = int(tf.argmax(olasiliklar[0]))
        tahmin_puani = olasiliklar[0, tahmin_numarasi]
    gradyanlar = kayit.gradient(tahmin_puani, ozellik_haritasi)

    # Kanalları gradyan ortalamasıyla ağırlıklandır, eksi değerleri at, 0-1 arasına getir
    kanal_agirliklari = tf.reduce_mean(gradyanlar, axis=(1, 2))
    isi_haritasi = tf.nn.relu(tf.reduce_sum(ozellik_haritasi[0] * kanal_agirliklari[0], axis=-1))
    isi_haritasi = isi_haritasi / (tf.reduce_max(isi_haritasi) + 1e-8)
    isi_haritasi = tf.image.resize(isi_haritasi[..., np.newaxis], (224, 224)).numpy()[..., 0]

    ornek = (resim, isi_haritasi, dosya_yolu.parent.name, sinif_adlari[tahmin_numarasi])
    if dosya_yolu.parent.name == sinif_adlari[tahmin_numarasi]:
        dogrular.append(ornek)
    else:
        yanlislar.append(ornek)

# Üst sıra 4 doğru, alt sıra 4 yanlış tahmin
grafik, eksenler = plt.subplots(2, 4, figsize=(14, 8))
for satir, ornekler in enumerate([dogrular, yanlislar]):
    for sutun, (resim, isi_haritasi, gercek_adi, tahmin_adi) in enumerate(ornekler[:4]):
        eksenler[satir, sutun].imshow(resim.astype("uint8"))
        eksenler[satir, sutun].imshow(isi_haritasi, cmap="jet", alpha=0.45)
        eksenler[satir, sutun].set_title(f"gerçek: {gercek_adi}\ntahmin: {tahmin_adi}", fontsize=9)
for eksen in eksenler.flat:
    eksen.axis("off")
grafik.savefig(drive_klasoru / "cikti" / "grad_cam.png", dpi=150, bbox_inches="tight")
plt.show()
