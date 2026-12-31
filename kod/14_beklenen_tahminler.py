from pathlib import Path

import numpy as np
from ai_edge_litert.interpreter import Interpreter
from PIL import Image

# Klasör yolları (proje klasörüne göre)
proje_klasoru = Path(__file__).resolve().parent.parent
model_klasoru = proje_klasoru / "model" / "model_2"
test_klasoru = proje_klasoru / "uygulama" / "assets" / "test"
cikti_yolu = proje_klasoru / "kod" / "14_beklenen_tahminler.txt"

girdi_boyutu = 224
tanima_esigi = 0.70

# Modeli ve sınıf adlarını yükle
etiketler = (model_klasoru / "etiketler.txt").read_text(encoding="utf-8").split()
yorumlayici = Interpreter(model_path=str(model_klasoru / "model_f16.tflite"))
yorumlayici.allocate_tensors()
girdi_numarasi = yorumlayici.get_input_details()[0]["index"]
cikis_numarasi = yorumlayici.get_output_details()[0]["index"]

satirlar = ["dosya|sinif|olasilik|karar"]
for resim_yolu in sorted(test_klasoru.iterdir()):
    # Resmi RGB olarak aç
    resim = np.asarray(Image.open(resim_yolu).convert("RGB"), dtype=np.float32)
    yukseklik, genislik = resim.shape[:2]

    # 224x224 bilinear için kaynak piksel konumları (tf.image.resize ile aynı formül)
    kaynak_y = (np.arange(girdi_boyutu) + 0.5) * yukseklik / girdi_boyutu - 0.5
    kaynak_x = (np.arange(girdi_boyutu) + 0.5) * genislik / girdi_boyutu - 0.5
    ust = np.maximum(np.floor(kaynak_y).astype(int), 0)
    alt = np.minimum(np.ceil(kaynak_y).astype(int), yukseklik - 1)
    sol = np.maximum(np.floor(kaynak_x).astype(int), 0)
    sag = np.minimum(np.ceil(kaynak_x).astype(int), genislik - 1)
    dikey_oran = (kaynak_y - np.floor(kaynak_y))[:, np.newaxis, np.newaxis]
    yatay_oran = (kaynak_x - np.floor(kaynak_x))[np.newaxis, :, np.newaxis]

    # Önce yatay, sonra dikey ara değer; değerler 0-255 kalır
    ust_satirlar = resim[ust][:, sol] + (resim[ust][:, sag] - resim[ust][:, sol]) * yatay_oran
    alt_satirlar = resim[alt][:, sol] + (resim[alt][:, sag] - resim[alt][:, sol]) * yatay_oran
    girdi = ust_satirlar + (alt_satirlar - ust_satirlar) * dikey_oran

    yorumlayici.set_tensor(girdi_numarasi, girdi[np.newaxis].astype(np.float32))
    yorumlayici.invoke()
    olasiliklar = yorumlayici.get_tensor(cikis_numarasi)[0]

    # En yüksek sınıf "diger" ise veya olasılık eşiğin altındaysa tanınamadı
    sinif_adi = etiketler[int(olasiliklar.argmax())]
    enyuksek = float(olasiliklar.max())
    karar = "Tanıyamadım" if sinif_adi == "diger" or enyuksek < tanima_esigi else sinif_adi
    satirlar.append(f"{resim_yolu.name}|{sinif_adi}|{enyuksek:.4f}|{karar}")

cikti_yolu.write_text("\n".join(satirlar) + "\n", encoding="utf-8")
print("\n".join(satirlar))
