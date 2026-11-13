# Tek çizimden nesneler + kırmızı rota

13 Kasım 2026. Bir imagegen görseli, yerel `gemma4:12b` ile tek çağrı.

`RESULTS.html` kendi içinde görselleri barındıran rapordur: orijinal girdi,
ham model kutuları/rotası, yaklaşık referans kutular, metre düzlemindeki birleşik
çıktı, nesne ölçüleri, ham ve birleşik JSON, promptlar ve süreler.

```powershell
python -u experiments/combined_scene_route/probe.py
python -u experiments/combined_scene_route/probe.py --analyze-only
python -u experiments/combined_scene_route/verify.py
```

İlk komut yeni bir model çağrısı yapar; diğerleri mevcut cevabı kullanır.
Bağımlılıklar mevcut kök `requirements.txt`, uygulamanın OpenCV bağımlılığı
ve yalnız HTML doğrulaması için Playwright/Chromium'dur.

- Model yalnız `artifacts/input.png` ve `prompt.txt` aldı. Beklenen koordinatlar,
  yaklaşık referans kutuları ve CV noktaları modele gönderilmedi.
- Görseldeki 50 × 30 m notunu doğru okudu; beş nesne türünü adlandırdı. Bu,
  beş kutunun doğru yerleştiği anlamına gelmiyor: özellikle yol kutusu hatalı.
- Ham model JSON'unda hem `objects` hem `route` var. `combined.json`, model
  kutularını değiştirmeden metreye çevirir; `model_route` orijinal model rotası,
  `route` ise ayrıca çıkarılan CV rotasıdır. Kaynakları açıkça belirtilmiştir.
- Otomatik çerçeve bulma başarısız oldu: nehir siyah sınırı kesiyor. Dört harita
  köşesi gerçek girdi incelenerek elle işaretlendi. Kutular ve rota noktaları
  elle düzeltilmedi. Köşeler JSON'da kaydedildi.
- Eski kırmızı filtresi kahverengi parçalar da seçti. Bu deney için HSV
  H=0…5 veya 170…179, S≥170, V≥120 filtresi kullanıldı. Kural bu girdi
  incelendikten sonra seçildi; bağımsız test başarısı değildir. Uygulama kodu
  değişmedi. Mevcut iskelet ve çizgi sıralama algoritması kullanıldı.
- Ham CV yardımcı çıktısındaki eski 100 × 75 m varsayılanı kullanılmadı;
  son ölçek modelin okuduğu 50 × 30 m'dir. X ve Y ayrı ölçeklenir.
- Referans kutular insanın görselden yaklaşık çizdiği dış sınırlardır; kesin
  segmentasyon değildir. Model rotası/CV karşılaştırması da kesin doğruya
  karşı genel model değerlendirmesi değildir.
- 2D köprü-kutu kesişimi fiziksel geçiş kanıtı değildir. Bu turda Unreal veya
  RL çalıştırılmadı; yeni 3D sahne oluşturulmadı. Gerçek telefon fotoğrafı yok.
- Modelin malzeme etiketleri uygulama kataloğuna eşlenecek semantik etiketlerdir;
  rastgele Unreal dosya yolu üretilmez. Yükseklik bu çizimden çıkarılmadı.
- Çağrı sonunda model bellekten boşaltıldı. Ham akış, yanıt, parametreler,
  model bilgisi, ön kontrol hataları ve terminal kayıtları `artifacts/` içinde.

Görsel üretimi: built-in image_gen, 17.737 s. Tam üretim promptu
`artifacts/image_generation.json` içinde. Yerel model çağrısı: 31.167 s
(25.076 s model yükleme dahil). CV: 0.303 s. Bunlar tek çalıştırma süreleridir.
