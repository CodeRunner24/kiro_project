# Rota Atölyesi

Kâğıt fotoğrafındaki kırmızı rotayı veya kullanıcının ekranda çizdiği yolu mevcut Unreal fizik testi ve eğitilmiş politika ile birleştiren yerel arayüz. Fotoğraf yolunda perspektif düzeltme, kırmızı maske ve çizgi iskeleti kullanılır; görsel model çağrısı yapılmaz. Fareyle çizimde noktalar doğrudan alınır. Önceki deneylerin kaynak, veri ve model dosyaları değiştirilmedi.

## Kâğıt fotoğrafından rota

1. **Fotoğraf yükle** ile JPG, PNG veya WebP seç. EXIF yönü düzeltilir; en fazla 10 MB / 20 megapiksel kabul edilir. Telefon fotoğrafını bilgisayara aktarıp bu yerel ekranda seçebilirsin; sunucu yalnız bilgisayarın localhost adresinde çalışır, telefon için ağ üzerinden erişim açılmadı.
2. Otomatik bulunan harita çerçevesini kontrol et. Çerçeve yoksa sol üst → sağ üst → sağ alt → sol alt köşelerini seç. Fotoğraftaki bu alan mevcut **100 × 75 m** dünyaya eşlenir; fotoğraftaki ölçü yazısı bu adımda OCR ile okunmaz.
3. **Kırmızı rotayı çıkar** düğmesi çizginin sıralı koordinatlarını üretir. Başlangıç olarak soldaki uç seçilir; istenen yön farklıysa **Yönü çevir**. Birden fazla kırmızı nesne, dallanma, kesişme veya kapalı halka belirsizlik sayılır ve reddedilir. Fotoğraftan kapalı halkaya başlangıç/yön tahmin edilmez; fareyle çizilen sıralı döngüler önceki gibi kullanılabilir.
4. Hizalanmış fotoğraf ve çıkarılan rota haritada üst üste gösterilir. Kontrol edip **Onayla ve test et** ile mevcut oyuncuları çalıştır. Çıkan koordinatlar ayrıca JSON olarak indirilebilir.

Bu ekleme yalnızca **rotayı** fotoğraftan alır; fotoğraftaki ev/nehir/köprülerin dünya üretimi bu ekrana bağlanmış değildir. Görseldeki sahne, seçilen mevcut test dünyasına uygun olmalıdır. Gerçek insan çizimi/telefon fotoğrafı başarısı henüz ölçülmedi; beş kontrollü sentetik çizgi ve perspektif/gölge benzetimiyle sınandı. [Ölçümler, Gemma karşılaştırması ve gerçek Unreal bağlantısı](../../experiments/photo_path/RESULTS.html).

Her çıkarım ayrı kimlikle saklanır; kırpma/köşe değişikliği eski testin fotoğrafını değiştirmez. Fotoğrafın SHA-256'sı ve çıkarılan noktaların hash'i rota kaydına eklenir. Yeni çizgi çizersen fotoğraf kaynak bağı kaldırılır; fotoğrafı referans olarak gösterebilirsin. Kullanıcı fotoğrafları `uploads/` altında kalır ve Git'e eklenmez.

## Açılış

Proje kökünden:

```powershell
python -m pip install -r apps/route_lab/requirements.txt
./apps/route_lab/start.ps1
```

Ardından **http://127.0.0.1:17841/** adresini aç. Sunucuyu terminalden Ctrl+C ile kapatabilirsin; devam eden test varsa önce arayüzden iptal et.

Ön koşullar önceki RL pilotuyla aynı: Python, yerel Unreal 5.8.4 (`D:\epic\UE_5.8`), derlenmiş SketchWorld projesi, Demo haritası/materyalleri ve `experiments/rl_sensor/artifacts/policy.zip`. İlk kurulumda gerekirse `unreal/SketchWorld/Scripts/mvp.ps1 -Action Build`, ardından `-Action Setup` çalıştır. Çizim ekranı model eksikken de önizleme sunar; test başlatma kapalıdır. Yeni model indirilmez veya eğitim başlatılmaz.

## Kullanım

1. Haritada A'dan B'ye tek çizgi çiz veya örnek rotayı aç. Yeni çizgi eskisinin yerini alır; geri alma, temizleme ve yön çevirme desteklenir.
2. Sahneyi ve test oyuncusunu seç. PPO, sensörlü kontrolcü veya ikisini karşılaştırma seçilebilir. Rota notu aynen kaydedilir; hareketi çizginin sırası belirler.
3. **Rotayı önizle** ile metreye dönüşmüş yolu ve sıralı kontrol noktalarını gör. Suyun veya engelin içinden geçen yol hakkında uyarı verilir; rota gizlice değiştirilmez. Başlangıç yürünebilir olmalıdır.
4. **Onayla ve test et** ile gerçek Unreal karakter fiziğinde çalıştır. Motor açılırken geçen süre, test ilerlemesi ve canlı terminal kaydı görünür. Aynı anda tek test çalışır. İptal açılış sırasında istenirse motor bağlantısı kurulunca kapatılır; açılış hatasında bağlantı zaman aşımı en fazla 90 saniyedir.
5. Gerçekleşen yolu zaman çizelgesi ve hız seçimiyle oynat. Başarı, düşme ve süre aşımı ayrı gösterilir. Her koşu için JSON, PNG, bağımsız HTML raporu ve tam terminal kaydı tutulur.

Rotayı JSON olarak dışa aktarabilir ve tekrar yükleyebilirsin. Çalışan veya tamamlanmış test sayfa yenilendiğinde aynı sekmede geri yüklenir. Çizimi veya ayarları değiştirmek eski önizlemeyi geçersiz kılar; yeniden önizleme gerekir. Geç gelen eski önizleme yanıtı yeni çizimin yerine uygulanmaz.

## Ölçek ve kapsam

Bu sürüm mevcut **100 × 75 metre** sahneyi kullanır. SVG çizim alanı 1000 × 750 birimdir; X → dünya X, Y → dünya Y, yani 10 çizim birimi = 1 metre. Başlangıç tam çizilen noktaya yerleştirilir; eğitimdeki rastgele başlangıç sapması kullanıcı testinde uygulanmaz. Önizlemedeki kontrol noktaları aynı sırayla teste verilir; her biri 1,25 metre yarıçapla tamamlanır. Test sınırı 300 aksiyon / 40 oyun saniyesidir.

Arayüz ve kayıt oynatımı kuşbakışıdır. Arkada gerçek 3D Unreal fiziği NullRHI ile çalışır; canlı 3D viewport gösterimi bu sürümde yoktur. Mevcut PPO her yeni rotayı tamamlayamaz. Kullanıcı çizimi politikaya referans verir; yeni bir politika otomatik eğitilmez. Önceki 50 × 30 metre çizim deneyleri ve eğitim araçları kendi akışlarında korunur; bu ekran onları değiştirmez.

Her test `runs/<benzersiz-kimlik>/` klasörüne yazılır. `route.json` özgün çizim, not ve önizleme hash'ini; `result.json` gerçek fizik durumlarını ve model hash'ini içerir. `report.html`, `result.png`, `terminal.log`, `engine.log` de aynı klasördedir. Bu kullanıcı kayıtları Git'e otomatik dahil edilmez. Çizim değiştirildiğinde önceki koşu dosyaları silinmez.

## Doğrulama

```powershell
python -m unittest discover -s apps/route_lab -p test_app.py -v
# Arayüz sunucusu açık olmalı; testler gerçek Chromium ve Unreal kullanır:
python apps/route_lab/validate_ui.py
python apps/route_lab/validate_edges.py
python apps/route_lab/verify_preservation.py
```

Tarayıcı testleri için ayrıca yerel Playwright ve Chromium gerekir; uygulamanın kullanımı bunlara bağlı değildir.

Gerçek fare çizimiyle ileri ve ters iki rota sınandı. İleri rotayı PPO ve kontrolcü tamamladı. Ters rotada PPO 40 oyun saniyesinde bitiremedi; kontrolcü tamamladı. İki karşılaştırma koşusunun her biri yaklaşık 13 saniye duvar saati sürdü; tüm arayüz testi yaklaşık 35 saniyede bitti. Bunlar arayüz entegrasyon testidir, genel politika başarısı ölçümü değildir.

Başlatma sırasında sayfa yenileme, tamamlanmış sonucu yenileme, eşzamanlı test reddi, iptal, dışa/içe aktarım, bozuk dosya, geciken önizleme, mobil yerleşim ve oynatım sınandı. `validation/` gerçek tarayıcı PNG'lerini ve JSON doğrulamalarını içerir. Sekiz uygulama testi, mevcut dört sensör/beş rota testi ve üç Unreal otomasyon testi geçti. Önceden var olan 168 dosya hash ile karşılaştırılır.
