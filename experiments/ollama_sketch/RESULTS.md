# Gemma yerel görsel deneyi

Model: `gemma4:12b`. Üç sentetik diyagram; gerçek el çizimi başarısı ölçülmedi.

| Girdi | Bulunan tür | Ortalama kutu IoU | Köprü ilişkisi | Süre (sn) |
|---|---:|---:|---|---:|
| baseline | 5/5 | 0.586 | True (beklenen True) | 22.72 |
| wide_river | 4/5 | 0.435 | True (beklenen False) | 1.41 |
| translated | 5/5 | 0.643 | True (beklenen True) | 1.62 |

## Nesne bazında kutu örtüşmesi

| Nesne | İlk harita | Geniş nehir | Kaydırılmış |
|---|---:|---:|---:|
| forest | 0.737 | 0.729 | 0.920 |
| river | 0.869 | 0.919 | 0.856 |
| house | 0.554 | 0.343 | 0.771 |
| bridge | 0.232 | 0.184 | 0.000 |
| road | 0.540 | 0.000 | 0.670 |

## Kaymayı takip etme

Gerçek kayma x=60, y=70 piksel. Model merkezlerinin tahmin ettiği kayma:

| Nesne | Tahmin dx | Tahmin dy | Kayma hatası (px) |
|---|---:|---:|---:|
| forest | 58.88 | 34.56 | 35.46 |
| river | 62.46 | 18.43 | 51.63 |
| house | 58.37 | 111.74 | 41.78 |
| bridge | 62.46 | 38.40 | 31.70 |
| road | 36.35 | -11.14 | 84.51 |

## Bu deneyde gözlenenler

- Üç yanıt da JSON olarak ayrıştırıldı ve bitiş nedeni stop olarak kaydedildi. Sınıfı bulmak, kutusunu doğru yerleştirmek değildir.
- İlk haritada 5/5 tür listelendi. Geniş nehirde road eksik; köprü kutusu yol tarafına uzatılmış.
- Kaydırılmış köprünün tahmin kutusu gerçek kutuyla örtüşmüyor (IoU=0).
- Geniş nehirde köprü iki kıyıya ulaşmadığı halde model true dedi. Bu geometrik ilişki hatasıdır; fiziksel/RL test sonucu değildir.
- İlk çağrının yaklaşık 20.36 saniyesi model yükleme; sonraki çağrılar yüklü modelle yapıldı. Bu süreler genel performans ölçümü değildir.
- Önerilen devam: model etiket ve niyet için aday olsun; geometri CV/dijital şekillerden çıkarılsın ve kullanıcıya gösterilsin. Fiziksel geçiş motor ve RL ile sınansın.
- Bu üç sentetik örnekten ince ayar veya sıfırdan eğitim gerekliliği sonucu çıkarılamaz. Önce gerçek çizimlerde ayrı değerlendirme yapılmalı.

IoU: tahmin kutusu ile gerçek kutunun kesişiminin birleşimine oranı. Eksik nesne 0 sayılır.

Yeşil kutu gerçek sınır, pembe kutu model tahmini. Model yalnızca PNG ve prompt aldı; gerçek koordinatlar verilmedi.
Tek sabit seed/sıcaklık, her girdide tek deneme. Aynı temel haritanın üç varyantı; bağımsız üç sahne değildir.
Kutular poligon/spline veya geçerli Unreal sahnesi değildir. Seçilen 0.1 m/piksel ölçeği görüntüden çıkarılmadı.
RL, Unreal üretimi, kararlı kimlik eşleştirme ve elle düzenleme koruma bu deneyde çalıştırılmadı.
Yükleme süresi ilk çağrının toplamına dahildir. JSON formatı zorlandı; belirli sınıf adları promptta verildi.
Ham yanıtlar, süreler, model bilgisi, prompt, gerçek kutular ve dönüştürülmüş taslaklar artifacts klasöründedir.
