# Çizimden oynanabilir dünyaya — uygulama TODO'su

Bu plan kullanıcının dış mekân fikrine aittir: arazi, orman, nehir, yol, ev, köprü ve yükseklik. Oda–kapı yaklaşımı kapsam dışıdır.

## İlk C++ MVP ilerlemesi

- [x] `unreal/SketchWorld/` altında bağımsız Unreal 5.8.4 C++ projesi oluşturuldu ve derlendi.
- [x] Metre cinsinden açık dünya sınırı ve nesne geometrisi kullanan iki elle yazılmış JSON hazırlandı. İlk alan 100 × 75 metre; görüntüden tahmin edilmedi.
- [x] Zemin, düz nehir, kutu ev ve köprü gerçek Unreal actor/component'lerine dönüşüyor. Materyaller uygulamanın kataloğundan yükleniyor.
- [x] Köprü uzunluğu 18 → 24 metre revizyonunda aynı actor güncelleniyor; ilk yükleme 4 yeni entity, revizyon 0 yeni/1 güncellenen/3 değişmeyen entity.
- [x] İlgisiz revizyonda evin elle değişen çatı materyali ve ayrı manuel dekor korunuyor; tekrar yükleme kopya üretmiyor.
- [x] Motor içindeki iki otomatik test ölçek, sınır, katalog doğrulaması, kimlik, koruma ve çarpışma sorgularını doğruluyor.
- [x] Gerçek Unreal render'ında ilk ve revize sahne görüntülendi; kaynak JSON'un ölçülü yerleşim PNG'si de hazırlandı.
- [x] Gerçek CharacterMovement'e betik hareket girdisi verilerek köprü üzerinden X=22 → 70 metre yürüyüş doğrulandı; köprü teması var, havada kalma yok. Kayıt 11.732 saniye (2 saniye hazırlık dahil); RL değildir.
- [ ] Görsel model çıktısını bu C++ sözleşmesine bağla; ham bbox'ları üretime hazır geometri sayma.
- [ ] Genel override/çatışma çözümü, poligon/spline geometri, arazi yüksekliği ve RL entegrasyonunu tamamla. Yukarıdaki ilk örnek bu kapsamların bitişi değildir.

Tekrar komutları ve kapsam: `unreal/SketchWorld/README.md`. Kanıtlar: `unreal/SketchWorld/Validation/`.

## Metre ölçeği ve iki çizim revizyonu

- [x] Kullanıcının genişlik/yükseklik değerlerini metreyle girdiği CLI ve ölçek çözümleme sözleşmesi eklendi.
- [x] İki kontrollü çizimde el yazısı fontlu `WORLD: 50 m x 30 m` notu yerel Gemma tarafından okundu; 50 × 30 metre gerçek Unreal koordinatlarına aktarıldı.
- [x] Kullanıcı tercihi / görsel ölçü notu ayrıldı; çelişkide açık seçim isteniyor, eksik ölçü uydurulmuyor.
- [x] Aynı görüntü verisi için açık kullanıcı seçimi 100 × 60 metreye taşındı; merkez, köprü uzunluğu ve arazi boyutu C++ actorlarında doğrulandı.
- [x] İki PNG'nin geometri kayıtlarından kaynak değişikliği çıkarıldı: nehir 6 → 14 metre. Bağımlı zeminle birlikte 2 actor güncellendi; ev ve köprü kimlikleri/elle çatı materyali korundu.
- [x] Görseldeki harita çerçevesi başlık/kenar boşluklarından ayrıldı; metre/piksel eşlemesi kaydedildi.
- [x] Modelin yanlış köprü geçişi yorumundan ayrı olarak, kod her uçta 2.5 metre boşluk hesapladı; Unreal çarpışma sorgusu gerçek boşluğu doğruladı.
- [x] Yerel model promptu, ham cevaplar, renk/malzeme önerisi ve nesne açıklamaları saklandı. Materyal üretimde uygulama kataloğundan seçiliyor.
- [ ] Kullanıcıya dönük görsel yükleme/ölçü onay ekranını ekle; mevcut deney CLI üzerinden kontrollü girdilerle çalışıyor.
- [ ] Gerçek insan el çizimi ve kâğıt fotoğrafında OCR, hizalama ve geometriyi ayrı veriyle ölç. Mevcut örnekler kodla çizilmiş, sabit paletli ve tek nesne/tür içeren diyagramlardır.
- [ ] Aynı türden çoklu nesne için genel kimlik eşleştirme ve silme/taşıma belirsizliği çözümünü geliştir.
- [ ] 3D görsel kaliteyi ve asset çeşitliliğini sonraki aşamada ele al; bu deneyde yalnız ölçek ve değişiklik doğrulandı.

Ayrıntılı sonuç: `experiments/sketch_revision/RESULTS.md`. Çalıştırma: `experiments/sketch_revision/README.md`.

## 1. Hedef

Kuşbakışı çizimden düzenlenebilir bir Unreal dünyası üretmek; çizim revizyonlarını kullanıcının elle yaptığı işleri koruyarak uygulamak ve dünyayı eğitilmiş bir RL karakteriyle gerçekten sınamak.

## 2. Neden bu hedef?

Değer, ilk sahne üretiminden sonra çizerek geliştirmeye devam edebilmek ve oluşan dünyada gerçek hareket sorunlarını görebilmektir. Görsel model yorumlama bileşenidir; sahne yönetimi ve test sonucu bizim doğrulanabilir sistemimizden gelir.

## 3. Başarı ölçütleri ve gereksinimler

- **R-01 / Çizim:** Desteklenen çizimde arazi, orman, nehir, yol, ev ve köprü yorumlanır; sınır ve etiketler kullanıcıya gösterilip düzeltilebilir.
- **R-02 / Üretim:** Onaylı sahne verisi Unreal'da düzenlenebilir, çarpışması olan nesnelere dönüşür; oyuncu dünyada yürür.
- **R-03 / Revizyon:** Nehir genişliği değişince ilgili su/geometri ve bağımlı geçiş kontrolleri güncellenir; ilgisiz nesne kimlikleri korunur. Aynı revizyon tekrar uygulanınca nesne çoğalmaz.
- **R-04 / Elle düzenleme:** Evin elle değiştirilmiş çatısı, orman/nehir revizyonunda korunur. Aynı özelliği iki kaynak değiştirirse açık çatışma gösterilir; geri alma çalışır.
- **R-05 / RL testi:** Öğrenilmiş politika karakterin hareket aksiyonlarını gerçekten üretir; sahne/politika sürümü, başlangıç, yol, düşme, takılma, süre ve hedef sonucu kaydedilir.
- **R-06 / Kanıt:** Köprüyü sınayan test köprü giriş–tabliye–çıkış kontrol noktalarını izler; başka yoldan hedefe gitmek köprü başarısı değildir. Ajan başarısızlığı geçilmezlik kanıtı sayılmaz.
- **R-07 / Kiro:** Geliştirmede gerçek spec, steering, hook ve gereksinim→test izi vardır. Ürün içinden MCP ile sahne okuma/değiştirme/test kullanımı ayrı doğrulanır.
- **R-08 / Teslim:** Belirlenen Windows ortamında tekrarlanabilir kurulum ve çalışan test build/araç erişimi; İngilizce açıklama, açık kaynak repo ve gerçek uçtan uca video.
- **R-09 / Görünüş ve kaynak:** Nesne açıklaması, çizimde gözlenen renk, istenen yüzey/malzeme ve bunların kaynağı ayrı saklanır. Özgün kullanıcı istemi değiştirilmeden ilgili çizim revizyonuna bağlanır. Gerçek Unreal materyalini bizim asset eşleme sistemimiz seçer; model dosya yolu üretmez.
- **R-10 / Fiziksel ölçek:** Kullanıcı metre cinsinden dünya genişliği/yüksekliğini girebilir veya çizime yazabilir. Ölçü notunun model yorumu görünür tutulur; çelişki kullanıcı kararıyla çözülür. Harita koordinatları seçilen ölçüye, ardından metre→Unreal santimetre dönüşümüne tabi tutulur.
- **R-11 / İki çizim:** Önceki ve yeni çizimden doğrulanmış geometri karşılaştırılır; değişen kaynak nesneler ve bağımlılıklar ayrılır. İlgisiz sahne nesneleri ve kullanıcı düzenlemeleri korunur, etkilenen geçiş testleri yeniden çalıştırılır.

## 4. Kısıtlar ve açık kararlar

- Kontrol edilen makine: RTX 5070 Ti, 16303 MiB VRAM, yaklaşık 31.7 GB RAM. Unreal+model+eğitimin eşzamanlı bellek kullanımı henüz ölçülmedi.
- Ollama yerel envanterinde `gemma4:12b` bulunuyor: 11.9B, Q4_K_M, vision capability. Bu bilgi kalite kanıtı değildir.
- İlk görsel deney üç kontrollü sentetik diyagramdır; gerçek el çizimi/fotoğraf başarısını temsil etmez. Model indirme ve eğitim bu ilk deneyin parçası değildir.
- Dünya ölçeği ve yükseklik kullanıcı tarafından belirtilir. Tek üstten görünüşten kesin yükseklik çıkarıldığı iddia edilmez.
- Unreal sürümü, eklenti uyumu ve editör aracı / bağımsız uygulama seçimi ilk teknik denemede kesinleştirilecek. Unreal Python/editör API'leri paketlenmiş runtime varsayılmayacak.
- RL projenin istenen işlevlerinden biridir. NavMesh veya sabit hareket betiği, RL'nin yerine tamamlandı diye gösterilmeyecek; karşılaştırma ve teşhis için kullanılacak.
- Resmî son tarih: 5 Aralık 2026 01.00 TSİ. Süre tahminleri ilk ölçülen teknik denemelerden sonra yazılacak; henüz eğitim süresi taahhüdü yok.

## 5. Mantık sırasına göre plan

### Aşama 0 — Yerel görsel modelin sınırını ölç (R-01)

- [x] Ollama model envanteri, capability, model kimliği ve quantization bilgisini kaydet.
- [x] Kodla koordinatları bilinen dış mekân haritası çiz; gerçek sınırları ayrı dosyada sakla.
- [x] Gemma'ya yalnız PNG ve açık koordinat sözleşmesi ver; gerçek cevapları prompta koyma.
- [x] İlk harita, genişletilmiş nehir ve kaydırılmış harita için ham yanıtları sakla.
- [x] Kutu IoU, merkez hatası, eksik/fazla nesne ve geçersiz koordinatları hesapla.
- [x] Köprü–nehir ilişkisini ve bilinen kaymanın takip edilmesini ayrıca değerlendir.
- [x] Girdi, gerçek/tahmin kutu PNG'leri, süreler, token bilgisi ve terminal kaydını üret.
- [x] Sonucu bu küçük deneyin kapsamıyla raporla; kutuyu poligon veya Unreal üretimi sayma.

**Bittiğinde:** Üç çağrının gerçek çıktısı ve görsel karşılaştırması incelenmiş olmalı. Sonuç kötü ise eğitim kararı vermeden önce hata türü ayrıştırılmalı.

**Gerçekleşen ilk deney:** Ortalama kutu IoU ilk haritada 0.586, geniş nehirde 0.435, kaydırılmış haritada 0.643. Geniş nehirde yol eksik ve köprü ilişkisi yanlış; kaydırılmış köprünün IoU'su 0. Bu sonuçlardan tam sahne üretimi veya gerçek çizim başarısı iddia edilmiyor. Ayrıntı: `experiments/ollama_sketch/RESULTS.md`.

### Aşama 1 — Unreal ve RL bağlantısını erken sına (R-02, R-05, R-08)

- [ ] Kurulu Unreal sürümünü ve uygun eklenti sürümlerini doğrula; sürümleri sabitle.
- [ ] Third Person karakteriyle küçük bir elle kurulmuş arazi–köprü parkurunda yürü.
- [ ] Schola veya Learning Agents için en küçük gözlem→aksiyon→reset döngüsünü çalıştır. Önce tek entegrasyon yolu seç; ikisini birden ürünleştirme.
- [ ] Kısa eğitim koşusunda politika ağırlığının güncellendiğini, kaydedilip yeniden yüklenebildiğini doğrula. Bu koşuyu öğrenilmiş başarı kanıtı sayma.
- [ ] Görsel model, Unreal ve RL için VRAM/CPU/RAM ve simülasyon adım hızını ölç; gerekiyorsa işleri sırayla çalıştır.
- [ ] Hedef teslimde örnek açma, yürüme ve politika çıkarımını küçük test build/araç üzerinde erken dene.

**Bittiğinde:** Motorla gerçek etkileşim, reset ve checkpoint yükleme çalışmalı; dağıtım yolu açık olmalı. Eğitim süresi için ancak bu ölçümlerden sonra bütçe çıkarılmalı.

### Aşama 2 — Ortak sahne sözleşmesi ve üretim (R-02, R-09)

- [ ] `schema_version`, `scene_revision`, kaynak çizim sürümü, koordinat eksenleri, metre ölçeği ve seed alanlarını tanımla.
- [ ] Arazi için yükseklik verisi; nehir/orman için poligon; yol için merkez çizgisi+genişlik; ev için footprint+yön; köprü için uçlar+tabliye+bağlı nehir sakla.
- [ ] Kararlı entity kimliği, asset anahtarı, sahiplik, bağımlılık ve kullanıcı override alanlarını tanımla.
- [ ] Sahne ve nesne düzeyinde `description` alanını tanımla. Model açıklamasını kullanıcı metninden ayır; açıklama tek başına doğrulanmış geometri veya test sonucu sayılmasın.
- [ ] `appearance.drawing_color` ve `appearance.drawing_color_hex` ile çizimde gözlenen rengi; `surface.material_type` ile istenen malzeme türünü (ör. `mud`, `soil`, `wood`) ayrı tut. `brown` renk, `mud` malzeme türüdür. Renkten malzemeye geçiş sözlük, kullanıcı notu veya onaylı model önerisiyle açıklansın.
- [ ] Alanların kaynağını belirt: kullanıcı seçimi, kullanıcı notu, görüntüden ölçüm, renk sözlüğü veya model önerisi. Bilinmeyen malzemeyi uydurma; boş/kararsız durumu kullanıcıya göster.
- [ ] `original_prompt` içinde kullanıcının özgün istemini değiştirmeden, çizim revizyonu düzeyinde sakla. Kullanıcı yalnız görsel verdiyse bu alan boş olabilir; kullanıcı adına istem üretme. Ayrı nesneler bu kayda referans verebilsin.
- [ ] Modele gönderilen gerçek talimatı (`model_prompt`), model kimliğini, üretim ayarlarını ve ham yanıtı da ayrı deney/yorum kaydında sakla; bunları `original_prompt` ile karıştırma.
- [ ] İzinli malzeme türü → katalog anahtarı → gerçek Unreal materyal referansı eşleme tablosu oluştur. Örnek: `mud` → katalogdaki çamur materyali. Gerçek materyal ve dosya yolunu uygulama seçsin; model yalnız izinli anlamsal değer önersin.
- [ ] Bilinmeyen malzeme/katalog anahtarını ve modelin döndürdüğü dosya yollarını doğrulamada yakala; sessizce rastgele asset kullanma. Kullanıcı seçimi veya açıkça belirtilen varsayılan yoluyla çöz.
- [ ] Geçersiz referans, poligon, ölçek, asset ve sürümü sahneye uygulanmadan reddet.
- [ ] Elle yazılmış geçerli veriden küçük dış mekânı Unreal'da üret; hazır, kullanım hakkı olan assetler kullan.
- [ ] Karakter boyutu, çarpışma, köprü giriş yüksekliği ve zemin geçişlerini kontrol et.

**Bittiğinde:** Elle yazılmış veriden oynanabilir dış mekân oluşmalı ve sahne tekrar açılabilmeli.

### Aşama 3 — Çizimden geometri ve anlam çıkarımı (R-01, R-09)

- [ ] İlk sözlüğü tanımla: arazi/orman/nehir/yol/ev/köprü, başlangıç ve hedef, ayrı yükseklik notu.
- [ ] Dijital çizimde doğrudan şekil verisini kullan; PNG/fotoğrafta hizalama, renk ve kontur yolunu ekle.
- [ ] Gemma'nın etiket/not/ilişki önerisini geometriden ayrı kaydet; şema doğrulaması yap.
- [ ] Görsel deneyin sonraki sürümüne nesne açıklaması, gözlenen renk ve malzeme önerisini ekle. Kahverengi şekil tek başına `mud` kanıtı olmasın; kullanıcı notu/renk sözlüğüyle belirtilen malzeme ile modelin tahminini ayrı değerlendir.
- [ ] Özgün istemin birebir korunduğunu, açıklama ve renk alanlarının doğrulandığını, `mud` eşlemesinin gerçek katalogdan geldiğini ve uydurma dosya yolunun reddedildiğini kontrol et.
- [ ] Serbest model kutularını otomatik olarak kesin sınır kabul etme; poligon/spline çıkarımı ve düzeltme ekranı ekle.
- [ ] Farklı kişilerden/çizimlerden ayrılmış geliştirme ve saklı değerlendirme girdileri oluştur. Aynı haritanın revizyonlarını bağımsız örnek sayma.
- [ ] Basit CV ile Gemma katkısını aynı girdilerde karşılaştır. Sınır hatası kalırsa SAM gibi bir aday modeli ölç.
- [ ] İnce ayarı yalnız tekrarlanan ölçülmüş hata ve yeterli etiketli veri varsa değerlendir; genel görsel modeli sıfırdan eğitme işine başlangıçta girme.

**Bittiğinde:** Desteklenen gerçek çizim onaylı sözleşmeye dönüşüp Unreal'da yerleşim korunarak açılmalı. Sentetik deney ile gerçek çizim sonuçları ayrı raporlanmalı.

### Aşama 4 — Revizyon, kimlik ve elle düzenleme (R-03, R-04)

- [ ] Dijital şekil ID'lerini koru; raster revizyonda hizalama ve tür/konum/şekil/ilişki eşleştirmesi yap.
- [ ] Düşük güvenli eşleşmeyi kullanıcıya sor; oda adı/etiket gibi değişebilir metinleri kimlik sayma.
- [ ] Ekleme, güncelleme ve silme farkını hesapla; nehir→köprü/kıyı/test bağımlılıklarını genişlet.
- [ ] Entity/bölge bazlı seed kullan; ilgisiz orman parçaları revizyonda rastgele değişmesin.
- [ ] Üretilen temel değerleri kullanıcı override'larından ayır. Ayrı manuel dekor ile üretilen evin çatısındaki değişikliği ayrı test et.
- [ ] Sürüm denetimi, önizleme, tek işlemde uygulama, hata halinde geri dönüş ve undo ekle.
- [ ] Aynı yamanın tekrarı, çatı koruması, silme çatışması ve işlem ortası hata senaryolarını doğrula.

**Bittiğinde:** Nehir değişir, ilgili parçalar yenilenir, ev çatısı ve ilgisiz nesneler korunur; aynı yama kopya üretmez.

### Aşama 5 — RL test oyuncusunu eğit ve ölç (R-05, R-06)

- [ ] İlk gözlem: hedef yönü/mesafesi, hız, yere temas, yerel engel ve uçurum sensörleri. Görüntüden RL'yi ayrı genişletme olarak tut.
- [ ] Aksiyon: hareket, dönüş, zıplama. Eğitim ve testte aynı karakter/kapsül/hareket parametrelerini kullan.
- [ ] Ödülü hedefe ilerleme+belirlenen geçişe uyma+ulaşma üzerinden kur; boşluk, takılma ve süre aşımını kaydet. Ödül kestirmelerini incele.
- [ ] Önce düz hedef, sonra geniş köprü, ardından dar köprü/eğim/basamak; eğitim parkurlarını çeşitlendir.
- [ ] PPO gibi hazır algoritma uygulamasıyla politikayı eğit. Kullanılırsa insan gösterimi/taklit ön eğitimini ve RL katkısını ayrı belgele.
- [ ] Eğitim ve saklı test parkurlarını ayır; erişilebilir ve kasıtlı kopuk örnekleri ayır. Kopuk sahneleri yanlışlıkla her zaman çözülebilir eğitim görevi sayma.
- [ ] Politikayı sabitle; yeni çizimlerden üretilen dünyalarda yeniden eğitim olmadan birden fazla deneme yap.
- [ ] Aynı parkurlarda NavMesh/basit kontrolcü ve RL sonuçlarını ayrı göster; RL'nin ne kattığını ölç.
- [ ] Köprü kontrol noktası sırasını, yörüngeyi, başarısızlık konumunu, politika/sahne sürümünü ve başlangıç seed'ini kaydet.
- [ ] Başarı oranını örnek ve deneme sayısıyla raporla; ajan başarısızlığını imkânsızlık diye etiketleme.

**Bittiğinde:** Gerçek öğrenilmiş politika saklı parkurlarda sınanmış, başarısız geçiş tekrar oynatılmış ve düzeltme sonrası karşılaştırılabilir test yapılmış olmalı. Başarı eşiği pilot ölçümünden sonra kararlaştırılmalı.

### Aşama 6 — Kiro araç döngüsü ve kullanıcı deneyimi (R-07)

- [ ] `.kiro/specs/`, steering ve hızlı doğrulama hook'u oluştur; gerçek bir kusurun yakalandığı izi sakla.
- [ ] `inspect_world`: gerçek nesne, sürüm, bağımlılık ve override oku.
- [ ] `apply_scene_patch`: doğrulanmış sürümlü yamayı önizle/uygula; sonuçta etkilenen ve korunan nesneleri bildir.
- [ ] `run_playtest`: gerçek RL testini başlat; uzun işlerde job ID, ilerleme, iptal ve sonuç sun.
- [ ] Kiro'nun motor raporunu okuyup düzeltme önermesini göster; modelin yazdığı başarı metnini test sonucu kabul etme.
- [ ] Yükle→yorum düzelt→üret→oyna→çizimi değiştir→RL ile sına→düzelt akışını tek, anlaşılır yüzeyde tamamla.

**Bittiğinde:** Canlı araç çağrısı gerçek sahne ve gerçek test sonucu üzerinde çalışmalı; özel ACP arayüzü ancak ihtiyaç varsa eklenmeli.

### Aşama 7 — Uçtan uca kanıt ve teslim (R-08)

- [ ] Aynı dış mekânın ilk ve revize çizimini göster; ev çatısını elle değiştir.
- [ ] Nehri genişlet; kısa kalan köprüde RL denemesini kaydet. Fiziksel sonuca göre düşme/atlama/başarıyı raporla; önceden yazılmış başarısızlık oynatma.
- [ ] Köprüyü düzelt; aynı koşullarda yeniden sına ve çatı korumasını göster.
- [ ] Algılama, üretim, revizyon ve RL sürelerini ayrı ölç; terminalde geçen süreyi göster. Bilinmeyen ETA'yı tahmin diye sunma.
- [ ] Temiz Windows ortamında erişim/kurulum, örnek açma ve politika çıkarımını doğrula.
- [ ] README, lisanslar, varlık/model kaynakları, indirme adımları, sürümler ve bilinen sınırlamaları yaz.
- [ ] İngilizce ürün açıklaması, Kiro kullanım kanıtı ve üç dakikadan kısa gerçek uygulama videosunu hazırla.
- [ ] GitHub, uygulama/test build ve video bağlantılarını doğrula; jüri erişimini değerlendirme sonuna kadar sürdür.

## 6. Doğrulama

Her aşama için girdi, beklenen davranış, gerçek çıktı ve tekrar komutu birlikte saklanır. Önceki aşama başarısı sonraki aşama başarısı sayılmaz: kutu çıkarımı geometri üretimi değildir; sahne üretimi RL değildir; tek eğitim koşusu genelleme değildir.

## 7. Riskler ve önlemler

- Model şekli yanlış okur → PNG üzerinde gerçek/tahmin karşılaştırması, desteklenen sözlük ve kullanıcı onayı.
- Kutular sınırları temsil etmez → poligon/spline çıkarımı ve geometri denetimi.
- GPU belleği yetmez → model/Unreal/eğitim ölçümü ve sıra ile çalıştırma; kalite ölçülmeden model küçültmeyi başarı sayma.
- Eğitim yavaş veya başarısız → ilk parkurda adım hızı/öğrenme ölçümü; gözlem/ödül/reset hatasını büyük eğitimden önce çöz.
- Revizyon kullanıcı işini kaybettirir → temel+override kaydı, çatışma ve undo; nesne etiketi tek başına yeterli sayılmaz.
- Editör aracı paketlenemez → dağıtım yolunu Aşama 1'de doğrula.

## 8. Şimdiki ilk eylem

`python -u experiments/ollama_sketch/run_probe.py` ile yerel Gemma'nın üç kontrollü görüntüdeki gerçek çıktısını incele. Sonuç: `experiments/ollama_sketch/RESULTS.md` ve `artifacts/`.

## Planın kısa eleştiri ve revizyon kaydı (goal-plan-grill)

**İlk yaklaşım:** Görsel model→tam dünya→revizyon→en sonda RL. **İlk eleştiri: FAIL.** RL ve paketleme uyumsuzluğu çok geç ortaya çıkıyor; kutu çıkarımı gerçek sahne gibi algılanabilir.

**Revizyon:** Yerel görsel deneyin arkasına erken Unreal/RL/reset/checkpoint/dağıtım denemesi eklendi; geometri, ölçek, kimlik ve görsel kutular ayrıldı. **İkinci eleştiri: WEAK PASS.** Eğitim başarısı ile yeni çizime genelleme ve kullanıcı düzenlemelerinin sahipliği hâlâ ayrı kanıt gerektiriyor.

**Son revizyon:** Saklı test parkurları, tekrar koşulları, ayrı dekor/özellik override testleri ve aşama bitiş ölçütleri eklendi. **Son kapı: APPROVED — bu bir yürütme sırası onayıdır; henüz kurulmamış sistemin başarı veya süre garantisi değildir.**

Kaynaklar: [yarışma kuralları](https://kiroween.devpost.com/rules), [Ollama chat API](https://docs.ollama.com/api/chat), [Learning Agents](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/PluginIndex/LearningAgents), [Schola](https://gpuopen.com/amd-schola/). Oda–kapı raporundaki kapsam bu plana aktarılmadı.
