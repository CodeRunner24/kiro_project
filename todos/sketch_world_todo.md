# Çizimden oynanabilir dünyaya — uygulama TODO'su

Bu plan kullanıcının dış mekân fikrine aittir: arazi, orman, nehir, yol, ev, köprü ve yükseklik. Oda–kapı yaklaşımı kapsam dışıdır.

## 22 Kasım 2026 · Son workflow devri

- [x] R-30: Kodla üretilen Drawing 2 ve 2-B sahnelerinde sonradan eklenen ağaç korundu. Gerçek kâğıt fotoğrafı ölçümü açık.
- [x] R-31: Drawing 2-B PPO tekrarları `db7f9b5d` ve `bc13ea0a` işleri için kaydedildi. Seed 0, düzeltme öncesi 6/10 ve sonrası 10/10. Ayrı zaman atlamalı video, bir gap-bridge sahnesindeki checkpoint koşularını gösteriyor.
- [x] R-32: Sarı ay işareti gece ışığını açıyor. Gündüz, gece ve perili sahnelerin Unreal PNG'leri kaydedildi.
- [x] R-33: `6dd4daf`, Studio 41/41 ve 0 sayfa hatası. Script kontrollü yarış 9,83 sn, PPO replay 10,00 sn. İnsanla yarış videosu açık.
- [x] R-34 Codex/MCP koşusu: kullanıcı onayından sonra `doctor_2b` köprüsü 13,541 → 21,801 m. Seed 0 sonuçları PPO 6/10 → 10/10, referans 5/10 → 10/10. Kiro özel ajanının ekran kaydı açık.
- [x] R-27: Codex MCP onaylı yeniden test adımıyla kayıtlı demo 16 adım. Chromium 342/342 kontrol ve 0 sayfa hatası.
- [x] R-22: İngilizce altyazılı sessiz video taslağı 162,7 sn. Studio kaydı ve Codex MCP öncesi/sonrası grafiklerini içeriyor. Studio seed 0, 10 koşu/kontrolcü: revizyon 2 her iki kontrolcü 0/10 (`bde08641`), revizyon 3 her iki kontrolcü 10/10 (`d5596601`).
- [x] R-35: MIT metni, Devpost taslağı ve Kiro kanıt özeti hazır. Kullanıcının tamamlayacağı kayıt ve yayın işleri `docs/USER_TODO.md` içinde.
- [x] Studio playtest dışa aktarma ve yerel Unreal replay: r2 ve r3 JSON paketleri indirildi, `--compare` ile seed 0 ve aynı başlangıç noktalarında iki kontrolcü de 0/10 → 10/10. Replay job `75c99f340411402386ca7006e19bc561`.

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

## Image generation ile serbest çizim görünümü — iki test

- [x] Yerleşik image_gen aracıyla kalem dokulu bir kroki ve nehir genişletilmiş revizyonu üretildi; her biri yerel Gemma'ya bir kez verildi.
- [x] İki girdide 50 × 30 metre notu ve dört nesne türü okundu. İkinci girdide köprü bağlantısı yanlış yorumlandı; kutularda konum hataları gözlendi.
- [x] Eski sabit RGB çıkarımı iki görselde de başarısız oldu. Basit renk tonu köprü adayı da güvenilmez bulundu ve reddedildi; otomatik Unreal üretimine gönderilmedi.
- [x] Üretim/model yükleme/istek süreleri ve ham yanıtlar kaydedildi; model test sonunda VRAM'den çıkarıldı.
- [ ] Daha dayanıklı segmentasyon ve kullanıcıya sınır düzeltme/onay yüzeyi ekle. Bu AI görselleri gerçek insan çizimi/fotoğrafı değerlendirmesinin yerine geçmez.

Rapor: `experiments/imagegen_probe/RESULTS.html`. İki görselin üretim ve düzenleme promptları `artifacts/generation.json` içinde.

- [x] `true_bridge_spans_river = model_true AND birinci_uç_kara_teması AND ikinci_uç_kara_teması` kuralı eklendi. Tek büyük terrain kutusu yerine nehir kutusundan türetilen karşı kıyı kutuları ve köprü uç bantları kullanılıyor.
- [x] A örneği true, B örneği false verdi; tek taraflı temas/dikey köprü/eksik veri dahil 8 birim testi geçti. Ham model JSON'u korunuyor; sonuçlar ayrı `checked.json` dosyalarında.
- [x] Rapor çevrimdışı, görselleri gömülü HTML'e taşındı; kıyı ve uç kutuları açılıp kapatılabiliyor.
- [ ] Bu kutu yaklaşımını kıyı poligonu/maske kontrolüyle güçlendir. Özellikle kıvrımlı nehirde global bbox yanlış ret üretebilir; bu alan fiziksel geçiş kanıtı değildir.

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
- **R-12 / Kıvrımlı nehir:** Sözleşme v3'te nehir, y=0'dan dünya yüksekliğine artan y ile sıralı orta çizgi (`path_m`) ve sabit genişlik (`width_m`) taşır; Unreal çarpışması, köprü kontrolleri ve oyun testleri yerel nehir merkezini kullanır.
- **R-13 / Orman ve göl sınırı:** Orman ve göl `outline_m` çokgeni (3..64 nokta, şema 3) taşıyabilir; ağaçlar çokgen içinde üretilir, göl dilimlerle kurulur. Yazılı nottan ev yüksekliği ek (stretch) iştir ve kullanıcı onayı ister.
- **R-14 / Kimlik eşleme:** İki çizim arasında nesneler türe göre `linear_sum_assignment` ile eşlenir (merkez uzaklığı + 0,5 × boyut farkı, 8 m kapı); belirsiz eşleşmeler kullanıcıya sorulur, eşlenen nesne kimliğini ve elle düzenlemelerini korur.
- **R-15 / Canlı editör:** MCP dünyası açık Unreal Editor'a `ApplySceneJsonText` ile aktarılır, `find_actors` ile doğrulanır, görüntü yakalanır ve editörde oynatma başlatılır; uygun editör aracı yoksa bu iş durur ve raporlanır.
- **R-16 / Oynanabilir seviye:** Kırmızı rota başlangıç, kontrol noktaları ve hedefe (süreli) dönüşür; su gövdesi, dış zemin, sis ve görsel süsler çarpışmasızdır, RL sonuçları değişmez. Kayıt ve oyun modunda test karakteri Kenney mini karakteridir.
- **R-17 / Zıplayan test karakteri ve hedef odaklı keşif:** Ürüne zıplayabilen BC+PPO test karakteri eklenir. Yalnız hedefi bilen keşif deneyi, eğitimden önce yazılıp hash'lenen ayrı test setiyle, 3 tohumla ve iki referansla kıyaslanarak sonucu ne olursa olsun raporlanır.
- **R-18 / Stüdyo deneyimi:** Stüdyo tek ekran, varsayılan İngilizce (TR seçeneğiyle): adım çubuğu, çizim, büyük dünya görünümü, denetçi ve oyun testi rozetli revizyon zaman çizelgesi; seçim tüm panellerde bağlıdır. Chromium ile doğrulanır.
- **R-19 / Zengin çizim sözlüğü ve insan onayı:** Lejanttaki her sembol ve yazılı etiket sabit eş anlamlı tablosuyla katalog türüne eşlenir (çayır, tarla, kum, yel değirmeni, su değirmeni, kuyu, kamp ateşi, çadır, fener, tezgâh); eşlenemeyen etiket kullanıcıya sorulur. Emin olunmayan nesneler onaya işaretlenir; kullanıcı her bölge için varyant seçer (ör. yeşil alan → çim / çiçekli çayır / kuru ot / sonbahar) ve seçimi kullanıcı düzenlemesi olarak korunur.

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
- [x] İlk gözlem→aksiyon→reset döngüsü özel, yalnız yerel TCP bağlantısıyla çalıştırıldı; Schola/Learning Agents bu pilotta kullanılmadı. Gymnasium + Stable Baselines3 PPO, gerçek Unreal CharacterMovement'i kontrol ediyor.
- [x] Kısa PPO eğitimi yapıldı; checkpoint kaydedilip yeniden yüklenerek ayrı değerlendirmede kullanıldı. Sonuçlar yalnız kontrollü pilot kapsamındadır; genel öğrenilmiş başarı iddiası değildir.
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

## Kırmızı rota / gerçek Unreal RL pilotu — 12 Kasım 2026

- [x] Kontrollü kırmızı çizgi renk segmentasyonuyla çıkarıldı; açık 100 × 75 metre ölçeğiyle sıralı rota noktalarına dönüştürüldü. Dallanma/kopuk çizgi reddi dahil 5 test geçti. Gerçek kullanıcı çizimi henüz sınanmadı.
- [x] Yerel TCP üzerinden Gymnasium → gerçek Unreal CharacterMovement → gözlem → reset döngüsü kuruldu. Aksiyon başına tam 4 fizik karesi kontrol ediliyor; betik kontrolcüsü RL diye sunulmuyor.
- [x] PPO politikası 65.536 aksiyonda 143,186 saniyede eğitildi (457,7 aksiyon/s). Checkpoint yeniden yüklenerek ayrı denemelerde kullanıldı.
- [x] Eğitilmiş politika: normal köprü 10/10, dar köprü 10/10, yeni rota 10/10; kopuk köprü 0/10 ve 10 fiziksel düşme. Tek eğitim tohumu ve sınırlı sahne ailesi; genel başarı/geçilmezlik iddiası yok.
- [x] Rastgele ve eğitimsiz politika 0/10; basit rota kontrolcüsü 10/10. Basit kontrolcü çizgiyi daha doğru izledi: ortalama 0,031 m, PPO 0,462 m. Bu görevde RL üstünlüğü gösterilmedi.
- [x] 70 değerlendirme bölümü / 9.615 durum kaydı, eğitim eğrisi, gerçekleşen yollar ve HTML tekrar oynatımı kaydedildi. Beş PNG incelendi; bağlı tarayıcı bulunmadığından gerçek tarayıcı görünümü doğrulanmadı.
- [x] Dengeli/güvenli/hızlı ödül profilleri yapılandırıldı; yalnız dengeli profil eğitildi. Profil değişimi yeni eğitim gerektiriyor.
- [ ] Kullanıcının rota çizmesi/düzeltmesi ve ödül profili seçmesi için gerçek arayüz ekle; çizgi onayını eğitimden ayır.
- [ ] Dönüş/zıplama, yerel engel algısı, farklı dünyalar, çoklu eğitim tohumları, başarısızlık teşhisi ve eğitim iptali desteğini genişlet.
- [ ] Farklı zorluklarda basit kontrolcü ile RL'yi karşılaştır; RL'nin ek değerini ölç. Paketlenmiş uygulama ve canlı 3D izleme henüz doğrulanmadı.

Rapor: [Kırmızı rota RL HTML](../experiments/rl_path/RESULTS.html). Tekrar: [RL pilot README](../experiments/rl_path/README.md).

## Rota üzerinde engel deneyi — 12 Kasım 2026

- [x] Aynı PPO checkpoint'i değiştirilmeden; aynı kırmızı rota ve eşleştirilmiş başlangıçlarla üç sahnede 90 deneme çalıştırıldı.
- [x] Engel rota dışında: PPO 10/10, basit rota kontrolcüsü 10/10. Rota üzerindeki 2 m geniş engel: PPO 10/10, basit kontrolcü 0/10. Engel 4 m genişletilince ikisi de 0/10.
- [x] Engel geometrisini bilen, elle yazılmış detour kontrolü her iki engelde 10/10 tamamladı; özgün sıralı kontrol noktaları değiştirilmedi. Bu kontrol adil bir RL rakibi değil, fiziksel geçiş olanağının doğrulamasıdır.
- [x] Küçük engelde PPO'nun X hareketinin durup Y hareketinin devam ettiği, yan yüz boyunca kayarak geçtiği kaydedildi. Genel engel algısı/kaçınma öğrenildiği iddia edilmedi; politika engelli sahnede eğitilmedi.
- [x] 13.982 durum kaydı, gerçek engel ışın kimliği/mesafesi, gerçek köprü zemin kimliği ve ölçülen simülasyon zamanı doğrulandı. Model hash'i değişmedi. Deney açılış/kapanış dahil 36,095 s, derleme ayrıca 7,99 s sürdü.
- [x] Üç Unreal otomasyon testi ve beş rota testi geçti. [HTML rapor](../experiments/rl_obstacle/RESULTS.html) ve üç PNG hazırlandı.
- [ ] Sonraki deneyde yatay engel sensörlerini politika gözlemine ekle; değişken engellerle eğitim ve eğitimde görülmeyen konum/genişliklerde test yap. Aynı bilgiye erişen gerçek bir kaçınma kontrolcüsüyle karşılaştır; dondurulmuş politikanın bu ölçümlerini koru.

## Yatay sensör + değişken engel eğitimi — 12 Kasım 2026

- [x] Gerçek Unreal karakterine 16 yönde 6 m menzilli yatay ışın sensörü eklendi; politika girdisi 15 → 31 oldu. Eski politika dosyası korundu; yeni bağlantılar başlangıçta sıfırdı ve başlangıç aksiyonları eski modelle tam eşleşti.
- [x] Değişken konum/genişlik/derinlik/Y kayması içeren engellerle 131.072 ek PPO aksiyonu, 308,534 s içinde eğitildi. 1.342 eğitim bölümü tamamlandı; tek eğitim tohumu 19.
- [x] Eğitim öncesinde kilitlenen beş yeni engel durumu ve rota dışı kontrol üzerinde toplam 240 deneme çalıştırıldı (120,936 s). Eğitim sonrasında saklı sonuca göre ek eğitim/model seçimi yapılmadı.
- [x] Kontrol hariç: eski PPO 0/50, yeni sensörlü PPO 20/50, aynı yeni model kör sensörlerle 10/50, aynı sensör bilgisine erişen basit kontrolcü 50/50. Yeni konum ve üst Y kayması geçildi; genişlik, birleşik boyut/konum ve alt Y kayması başarısız. Genel RL üstünlüğü iddia edilmiyor.
- [x] 240 denemede eşleştirilmiş başlangıçlar, özgün sıralı rota hedefleri, gerçek köprü zemin teması, fizik kareleri ve ölçülen zaman doğrulandı. Motor sensörleri bağımsız ışın/kutu kesişimiyle karşılaştırıldı; en büyük fark yaklaşık 0,00000461 m.
- [x] Dört sensör testi, beş rota testi ve üç mevcut Unreal otomasyon testi geçti. [HTML rapor](../experiments/rl_sensor/RESULTS.html), sensör taraması, eğitim/test dağılımı ve gerçekleşen yolların PNG'leri kaydedildi.
- [ ] Genel engelden kaçınma başarısı için daha çeşitli eğitim ve geçici rota sapması davranışını incele. Bu koşunun testleri artık görülmüş olduğundan sonraki iterasyonda yeni, önceden kilitlenen bir saklı küme oluştur; bu sonuçları karşılaştırma olarak koru.

Kullanıcının kendi rotasını çizmesi, istenen yolun sıralı hedefler olarak verilmesiyle uyumlu. Bu turda fikir sorusuna yanıt verildi; yeni çizim arayüzü eklenmedi.

## Kullanıcının çizdiği rotayı arayüze bağlama — 12 Kasım 2026

- [x] Ayrı `apps/route_lab/` yerel uygulaması eklendi. Kalemin sıralı noktaları doğrudan metreye çevriliyor; geri dönüş ve döngüler için görüntü modelinin koordinat tahminine ihtiyaç yok.
- [x] Çiz → önizle → onayla → gerçek Unreal testi → hareketi oynat akışı bağlandı. Başlangıç tam kullanıcı noktasına konuyor; önizlemedeki kontrol noktaları aynı sırayla kullanılıyor.
- [x] Mevcut PPO, sensörlü kontrolcü ve ikisini karşılaştırma seçenekleri eklendi. Eğitim veya model dosyasına yazma yapılmıyor.
- [x] İptal, aynı anda tek test, sayfa yenilenince teste/sonuca dönme, canlı terminal, süre/ilerleme, JSON içe/dışa aktarımı ve HTML/PNG sonuçları eklendi. Her koşu ayrı kimlikle saklanıyor.
- [x] Gerçek Chromium fare girdisiyle ileri ve ters iki çizim sınandı. İleri rotada iki oyuncu başarılı; ters rotada PPO süre aşımı, kontrolcü başarılı. Başarısızlık kullanıcıya açıkça gösteriliyor.
- [x] Masaüstü/mobil görüntü, oynatım, iptal, bozuk dosya ve geciken önizleme sınandı; JavaScript hatası yok. Sekiz uygulama, dört sensör, beş rota ve üç Unreal otomasyon testi geçti.
- [x] Önceden var olan 168 deney/kaynak/veri/model dosyası hash ile karşılaştırıldı; değişiklik yok. İlk HTML belgeleri de değiştirilmedi.
- [ ] Genel dünya boyutu/sahne seçimi ve canlı 3D viewport desteğini daha sonra genişlet. Bu arayüz mevcut 100 × 75 m sahnede çalışır; önceki ölçek deneyleri kendi akışlarında korunur.

Kullanım: [Rota Atölyesi](../apps/route_lab/README.md). Görsel doğrulama: [HTML rapor](../apps/route_lab/VALIDATION.html).

## Kâğıt fotoğrafından kırmızı rota — 13 Kasım 2026

- [x] Rota Atölyesi'ne gerçek JPG/PNG/WebP dosya yükleme bağlandı; EXIF yönü düzeltiliyor. Harita çerçevesi otomatik bulunuyor veya dört köşe kullanıcı tarafından seçiliyor. Rastgele kâğıt/rota bbox'ı dünya sınırı sayılmıyor.
- [x] Hizalama → kırmızı maske → çizgi iskeleti → sıralı koordinatlar → mevcut önizleme/Unreal testi zinciri eklendi. Kesin koordinatlar CV ile çıkarılıyor; LLM çıktısı diye sunulmuyor. Yön tahmin edilmiyor; soldaki uç A seçilip kullanıcıya ters çevirme sunuluyor.
- [x] Beş kontrollü çizim sınandı: düz, kırık, sola geri dönen, yumuşak eğri ve perspektif/gölge/gürültü örneği. Ortalama hatalar 0,545 / 0,272 / 0,071 / 0,631 / 0,916 piksel; son koşuda çıkarım 0,14–0,28 s. İki ayrı kırmızı çizgi ve dallanma reddedildi; kapalı halka da birim testinde reddediliyor.
- [x] Gemma4:12b ayrıca iki hizalanmış örnekte denendi. Yolun genel şeklini buldu; ortalama hatalar 16,24 / 35,31 piksel oldu. Model çağrıları 26,70 s (25,19 s yükleme dahil) ve 1,03 s sürdü; sonunda model bellekten boşaltıldı.
- [x] Gerçek Chromium fotoğraf yüklemesiyle çıkarılan dört nokta yeniden çizilmeden gerçek Unreal'a gönderildi. PPO ve kontrolcü köprüyü tamamladı; ilk nokta [222,310] piksel → [22,2;31,0] metre. Rota uzunluğu bağımsız olarak 52,69 m doğrulandı.
- [x] Fotoğraf kaynak hash'i ve nokta hash'i rota JSON'una bağlandı; her çıkarım ayrı ve değişmez klasörde tutuluyor. Yeni kırpma eski testin fotoğrafını değiştirmiyor. Dosya yükleme/yön çevirme/mobil görünüm/yenileme/manuel köşe ve belirsizlik durumları sınandı.
- [x] Doğrulamada görülen rota uzunluğu değişken çakışması ve Windows durum dosyası paylaşım hatası düzeltildi; regresyon testleri eklendi. Fotoğraf akışı ve eski çizim arayüzü yeniden geçti. 14 uygulama ve mevcut 9 Python testi geçti; önceki 156 deney/kaynak/model dosyası hash ile değişmeden doğrulandı.
- [ ] Gerçek insan çizimleri ve telefon kamera fotoğraflarıyla ayrı bir veri kümesinde ölç. Bu testte üretilen gölge/perspektif örneği gerçek kamera görüntüsü değildir.
- [ ] Fotoğraf dünya nesneleri/ölçü OCR akışını mevcut rota arayüzüne ayrıca bağla. Şu an fotoğraftan yalnız rota çıkarılıyor ve mevcut 100 × 75 m test dünyasına eşleniyor; telefon için LAN/uzak sunucu erişimi açılmadı.

[Fotoğraf rotası HTML raporu](../experiments/photo_path/RESULTS.html).

## Birleşik çizim deneyi ve yarın devam — 13 Kasım 2026

- [x] Tek imagegen görselinde nesneler, kırmızı rota ve 50 × 30 m ölçüsü birlikte Gemma4:12b'ye verildi. Tek ham JSON'da beş nesne türü, ölçü ve 12 rota noktası döndü. CV rotası 29 nokta / 55,50 m. Model rotası ile CV arasındaki ortalama uzaklık 1,45 m; yol kutusu hatalı. Kutular ve rota noktaları elle düzeltilmedi.
- [x] Girdi, ham kutular, yaklaşık referanslar, metre düzlemi, ölçü tablosu, ham/birleşik JSON, prompt ve süreleri içeren [HTML rapor](../experiments/combined_scene_route/RESULTS.html) hazırlandı. 22 doğrulama geçti; Ollama modeli bellekten boşaltıldı.
- [x] Sınırlamalar kaydedildi: otomatik çerçeve bulma başarısız olduğundan köşeler elle işaretlendi; kahverengi parçaları ayırmak için deneyde kırmızı filtresi daraltıldı. Mevcut uygulama kodu değişmedi. Bu tur yalnız 2D çıkarım; Unreal/RL çalıştırılmadı.
- [ ] **Kullanıcı kararı: SAM 2 yerine SAM 3.1 yerelde indirilip denenecek.** Bu tur indirme/kurulum/çıkarım yapılmadı. Devamda önce resmi model adı, checkpoint, lisans ve yerel donanım gereksinimleri doğrulanacak; farklı modele sessizce geçilmeyecek.
- [ ] SAM 3.1 ile nesne maskelerini çıkarıp mevcut Gemma kutularıyla aynı görselde karşılaştır. Maskelerden ev/köprü için açı ve boyut, orman için çokgen, nehir/yol için kıvrımlı sınır çıkarımını değerlendir. Kırmızı rota ve nesneler aynı koordinat düzleminde tek JSON'da korunacak.
- [ ] Mevcut görsel ve eğik köprü/kıvrımlı yol içeren ikinci örnekte şekil, konum, açı ve süreleri ölç; gerçek telefon fotoğrafı başarısı olarak sunma. SAM 3.1'in bu çizimlerde başarısı henüz bilinmiyor.

## Kiro çalışma düzeni ve SAM 3.1 kurulumu — 18 Kasım 2026

- [x] `.kiro/steering/` (product, tech, structure, evidence-rules, scene-contract), `.kiro/hooks/` (sahne sözleşmesi, hızlı Python testleri, tur sonu kanıt kontrolü) ve `scripts/kiro_checks.py` eklendi. 12 sahne ve 35 Python testi geçti.
- [x] `.kiro/specs/` altında spec'ler: `scene-to-unreal`, `drawing-interpretation`, `rl-playtest`, `route-lab`, `sam31-segmentation`, `kiro-world-tools` (MCP). Gereksinim kimlikleri R-01…R-11 ile bağlı.
- [x] SAM 3.1 resmi kodu ve Python 3.12 + torch 2.10.0 cu128 ortamı `D:\sketchworld_models\` altına kuruldu; GPU'da import ve CUDA doğrulandı. Checkpoint (`facebook/sam3.1`, gated) henüz indirilmedi: Hugging Face erişim onayı ve geçerli token gerekiyor.
- [x] `apps/world_mcp/` MCP sunucusu: `inspect_world`, `apply_scene_patch` (önizleme/uygula, beklenen revizyon, sözleşme doğrulaması, tekrar güvenliği, elle düzenleme çatışması), `record_manual_edit`, `revert_world`, `run_playtest`/`get_playtest`/`cancel_playtest`. 14 test geçti.
- [x] Unreal `SketchRLComponent` artık doğrulanmış sahne JSON'unu doğrudan alabiliyor (aynı parser). Derleme ve 3 Unreal otomasyon testi geçti.
- [x] Betikli MCP istemcisiyle gerçek Unreal döngüsü: temel sahnede iki kontrolcü köprüden geçti; nehir 12 → 22 m olunca ikisi de x ≈ 40,7 m'de düştü; köprü 18 → 28 m olunca ikisi de geçti. Evin elle değişen malzemesi korundu. Her sahnede kontrolcü başına tek koşu; toplam 81,3 s. [Rapor](../experiments/mcp_bridge_loop/RESULTS.html)
- [ ] Aynı döngüyü Kiro agent'ı MCP üzerinden yürütsün ve oturum kaydedilsin (önce `.kiro/settings/mcp.json` kullanıcı tarafından eklenmeli).
- [x] Çizimden dünya: şema v2 (orman, yol, yön açısı), Unreal'da ağaç/yol üretimi, CV çıkarıcı (`apps/sketch_to_world/`), 5 birim testi. Birleşik çizim → 6 nesne + 29 noktalı rota → MCP dünyası → gerçek Unreal: PPO ve referans kontrolcü köprüden geçti. Gerçek Unreal görüntüsü alındı. [README](../experiments/drawing_to_world/README.md)
- [x] Kiro agent'ı MCP araçlarını sohbetten kullandı: nehir genişletme → düşme → köprü uzatma → geçiş; elle düzenleme korundu.
- [ ] Perspektif kamera + `capture_view` MCP aracı; kıvrımlı nehir/orman çokgeni; ikinci çizimden revizyon; SAM 3.1 karşılaştırması; gerçek el çizimi seti.

Devam noktası: `experiments/combined_scene_route/README.md`; mevcut ham yanıtı yeniden model çalıştırmadan incelemek için `python -u experiments/combined_scene_route/probe.py --analyze-only`.

- [x] Gemma doğruluğu ölçüldü (çizim 2, tek koşu): eski prompt IoU 0,53 → ızgara+yapılandırılmış 0,67; CV 0,83; **hibrit SAM 3.1 → Gemma denetimi → SAM kutu sorgusu 0,95**. Çizilen ağaçlar artık çizildiği yerde. [Rapor](../experiments/report_drawing_2/RAPOR.html)

- [x] RL rastgele çizim dünyaları (experiments/rl_worlds): 131.072 adım/312,8 s; kilitli 33 dünyada üç kontrolcü de aynı (25/25 çözülebilir, 3/3 çizim, kısa köprüde 2 başarı/3 düşme) — tavan etkisi. Sıradaki: zıplama aksiyonu ve boşluk dünyaları, yeni kilitli test seti.

- [x] Zıplama aksiyonu + boşluklu köprü dünyaları. Kilitli 30 dünya: yürüyen PPO boşlukta 3/15, gösterimsiz PPO 5/15 (hiç zıplamadı), taklit (BC) ve BC+PPO 15/15, elle yazılmış zıplayan referans 15/15; geniş boşlukta herkes 0/5. Property-based testler (4 özellik × 60 örnek) eklendi.

- [x] RL videosu (R-09, experiments/rl_video): gerçek Unreal'da render açık, karakteri takip eden kamera. Aynı donmuş PPO ve 1/30 s fizik adımı. Çizim 3 başarı (14,93 s), drawing_rev_b r2 geniş nehir düşme (3,73 s), r3 uzatılmış köprü başarı (10,0 s); her biri tek koşu, seed 0, sonuçlar headless playtest ile aynı. Sınır: render açıkken UE 5.8.4 10 render koşusunun 2'sinde RenderGraph assertion ile çöktü (nedeni bilinmiyor); kayıt aracı aynı koşuyu tekrarlıyor ve çökmeyi record.json'a yazıyor.
- [x] Fotoğraf girdisi: iç harita çerçevesi bulunuyor ve düzeltiliyor. Çit maskesinden renkli pikseller (çatı kenarı) atılıyor, çit kesik çizgi boyunca gri çizgi parçalarıyla büyütülüyor; L biçimli çit tek çoklu çizgi (3 nokta), yolun böldüğü parçalar birleşiyor. Sentetik fotoğrafta: ev 9,76 × 11,04 m (fixture 10,0 × 11,12), tek L çit; eski koşuda çatıda sahte çit vardı ve alt çit 1,1 m'ydi. Tek koşu; gerçek telefon fotoğrafı değil.

## Teslim hazırlığı — 19 Kasım 2026 (R-07, R-08)

- [x] MIT `LICENSE` eklendi (Devpost: lisans repo "About" bölümünde görünmeli). Üçüncü taraf lisansları README'de listelendi; model ağırlıkları ve Unreal repoda değil.
- [x] README İngilizce yeniden yazıldı: ne yapıyor, neden, chimera tablosu, ölçülen sonuçlar (örnek sayıları ile), kurulum, bilinen sınırlar.
- [x] `docs/KIRO.md`: "Kiro'yu nasıl kullandık" yazısı (steering inclusion türleri, 7 spec, 3 hook, MCP oturumu, bellek). Erken işin Codex ile yapıldığı açıkça yazıldı.
- [x] `.kiro/agents/level-doctor.md`: özel Kiro agent'ı; yalnız sketch-world MCP araçları, yazma işlemleri onay istiyor, dosya yazma yasak. Henüz gerçek bir oturumda denenmedi.
- [x] `docs/DEMO_SCRIPT.md`: 2:45 hedefli demo akışı. İngilizce chimera diyagramı `docs/frankenstein_en.png` (Türkçe sürüm değişmedi, hash aynı).
- [x] Unreal Editor'ün kendi MCP sunucusu (UE 5.8 `ModelContextProtocol` + `AllToolsets`, yalnız Editor hedefi) SketchWorld'de açıldı; port 8001 (`Config/DefaultEditorPerProjectUserSettings.ini`), `.kiro/settings/mcp.json` içinde `unreal-mcp`. Kiro bağlandı: `get_current_level` → `/Game/SketchWorld/Maps/Demo`, `find_actors` 14 aktör döndü. Derleme ve 3/3 Unreal otomasyon testi eklentiler açıkken geçti.
- [ ] Level Doctor agent'ını gerçek oturumda çalıştır, oturumu kaydet.
- [ ] Gerçek el çizimi + telefon fotoğrafı (kullanıcı), sonra demo videosu ve Devpost metni.

## Sahne sözleşmesi v3: kıvrımlı nehir ve sınır çokgenleri — 19 Kasım 2026 (R-12, R-13)

- [x] Yeni spec'ler: `drawing-intelligence-v3` (R-12/13/14, R-19a/b), `live-editor` (R-15), `playable-level` (R-16), `studio-experience` (R-18, R-19c); `rl-playtest` içine R-17. `cpp-build-reminder` hook'u eklendi.
- [x] Dünya deposu artık `revision.diff`'in ürettiği geometri alanlarını (`yaw_deg`, `path_m`, `width_m`, `tree_points_m`, `outline_m`) kabul ediyor; doğrulama yine sözleşmeden geçiyor (2 yeni test).
- [x] Şema 3, C++ ayrıştırıcı ve Python aynasında aynı kurallar ve aynı mesajlarla: nehirde `path_m` + sabit `width_m` (y=0'dan dünya yüksekliğine artan y, iki kıyıda kara, bbox yolu kapsar); orman/gölde `outline_m` (3..64 nokta). 8 yeni self-test mutasyonu reddediliyor.
- [x] Unreal: kıvrımlı nehirde arazi 160 dilim çiftinden kuruluyor (40 m dünya), su görseli çarpışmasız segment kutuları; L biçimli ormanda 17 gövde çokgen içinde; gölün girintisinde çarpıştırıcı yok. Unreal otomasyon testleri 5/5 geçti (`CurvedRiver`, `OutlinePolygons` yeni).
- [x] Köprü ön kontrolü, başlangıç kontrolü, köprü geçiş tespiti, sonuç çizimi ve Stüdyo kaplaması yerel nehir merkezini/genişliğini kullanıyor (5 yeni test).
- [x] Gerçek Unreal oyun testi (NullRHI, 1 koşu, sıfırlama tohumu 0, PPO deterministik, 15,0 s duvar süresi) elle yazılmış `curved_river` fixture'ında: dondurulmuş PPO 10/10 kontrol noktası, el yazımı reaktif referans 10/10; ikisi de terrain_1 → bridge_1 → terrain_1, köprü geçildi. Kanıt: `experiments/drawing_v3/artifacts/contract_check/`.
- [ ] Sınır: nehir genişliği yol boyunca sabit; nehir yalnız yukarıdan aşağı (y'de monoton) akabiliyor; tek nehir. Dilimler basamaklı kıyı üretir (en fazla 0,25–2 m adım). Fixture'lar çizimden çıkarılmadı; çizimden kıvrımlı nehir/çokgen çıkarımı (FEAT-002) henüz yok.
## Çizim zekâsı v3: kıvrımlı nehir, sınır çokgenleri, kimlik eşleştirme — 19 Kasım 2026 (R-12, R-13, R-14)
- [x] R-12 çıkarım: satır satır mavi aralıklardan nehir. Düz yaklaşımın en büyük hatası ≤ 1,0 m ise eski düz kutu (şema 2) aynen kalıyor; değilse şema 3 `path_m` merkez hattı + sabit (medyan) `width_m`. Medyanın 0,9 katından dar satırlar (eğik köprünün kısmen örttüğü satırlar) düzlük testine ve merkez hattına katılmıyor; yoksa düz nehirde eğik köprü sahte kıvrım üretiyordu. Köprü testi nehrin köprü satırındaki yerel aralığını kullanıyor. CV ve hibrit maskeler aynı yardımcıyı kullanıyor.
- [x] R-13 çıkarım: orman (CV ve hibrit birleşik maske) ve gölde (hibrit ve artık CV) en büyük dış kontur → ≤ 64 noktalı `outline_m`. Bölge bbox elipsine zaten uyuyorsa (IoU ≥ 0,9) çokgen eklenmiyor, sahne şema 2 kalıyor. CV'de harita kenarına değmeyen mavi bölgeler artık göl; önceden nehre karışıyordu.
- [x] R-14 kimlik: tür başına `linear_sum_assignment`, maliyet = merkez uzaklığı + 0,5 × boyut farkı (L1), 8 m kapı. Her eşleşmede maliyet, pay, aday sayısı ve `ambiguous` (pay < 1,5 m ve ≥ 2 aday). Stüdyo `revision_plan.json` ve günlüğe belirsiz eşleşmeleri yazıyor. `scipy>=1.11` requirements'a eklendi.
- [x] Uçtan uca deney `experiments/drawing_v3/` (kodla çizilmiş sentetik girdi, gerçek el çizimi değil; her ölçüm 1 koşu): CV a merkez hattı ort./maks. hata 0,125/0,358 m, genişlik 6,00 m (gerçek 6), orman IoU 0,912, göl IoU 0,887, 0,501 s. CV b genişlik 9,00 m (gerçek 9). Hibrit SAM 3.1 + gemma4:12b (57,0 s): merkez hattı 0,13/0,33 m, genişlik 5,94 m, ama orman IoU 0,044 ve göl IoU 0,596. Revizyon a → b: 7/7 eşleşme doğru, 0 belirsiz, 0 ekleme/silme; river_1 ve house_1 güncellendi, r2 uygulandı. Gerçek Unreal oyun testi (NullRHI, tohum 0, PPO deterministik): r1 ve r2'de PPO ve el yazımı reaktif referans 15/15, ikisi de köprüyü geçti (r1 18,0 s, r2 15,1 s duvar süresi). Unreal render r1 ve r2 alındı. Gemma sonra boşaltıldı (`ollama ps` boş).
- [x] Hata bulundu ve düzeltildi: Stüdyo `pipeline.render` r2 ve sonrası revizyonlarda boş görüntü veriyordu (yeni -game süreci r2/base 1 sahnesini eski revizyon diye reddediyor). Render kopyası artık aynı nesnelerle r1/base 0. Boş ilk deneme kanıt olarak `render_r2_attempt1_stale/` içinde.
- [ ] Sınır: hibrit yol düz renkli sentetik girdide orman/gölde zayıf (SAM metin istemleri yalnız evleri buldu; orman maskesi yeşil alanın çevresindeki kâğıdı kapladı). Nehir y'de monoton ve sabit genişlikte; yerel genişlik farkı ölçülüyor ama modellenmiyor. Düz bir dünyadan kıvrımlı nehre geçen revizyon `path_m` eklemiyordu (yalnız iki tarafta da olan alanlar güncelleniyordu); inceleme iterasyon 2'de düzeltildi, aşağıdaki bölüme bakın. Unreal'da kıvrımlı nehrin su kutuları alt kenardan biraz taşıyor (görsel). Gerçek el çizimi/fotoğraf üzerinde ölçülmedi.
- [x] R-13 (ek): yazılı nottan ev yüksekliği önerisi (`apps/sketch_to_world/notes.py`). Gemma yalnız notu okuyor ve kutu veriyor; sayıyı kod ayrıştırıyor ('6 m', 'H 6 m', 'h=6m', '2 floors', '2 kat' × 3 m; 2..30 m), en yakın ev 8 m içindeyse öneri, sahne değişmiyor, kullanıcı onayı gerekiyor (5 birim testi). Gerçek koşu (kodla çizilmiş `drawing_v3_note.png`, 1 koşu, 11,3 s): Gemma iki notu da doğru okudu, 'H 6 m' → 6,0 m; ama kutusu yazının 3,35 m altındaydı, house_1'e 8,45 m → öneri çıkmadı (beklenen house_1 6 m). Sonuca bakıldıktan sonra ayar yapılmadı.
- [ ] Sınır: not kutusunun konumu modelden geliyor ve bu koşuda 3,35 m kaydı; kutu yerine CV ile metin bölgesi bulmak ya da kullanıcıya evi sormak açık iş.
## Zengin çizim sözlüğü + insan onayı, çıkarım kısmı — 19 Kasım 2026 (R-19a)
- [x] `apps/sketch_to_world/legend.py`: lejant etiketleri sabit eş anlamlı tablosuyla (EN/TR) katalog türüne eşleniyor (meadow, field, sand, windmill, watermill, well, campfire, tent, lamp, stall + mevcut türler). Eşlenemeyen ya da birden çok türe giden etiket ('grass', 'mill', 'water', 'shrine') sessiz tahmin değil, kullanıcıya soru oluyor.
- [x] Her çıkarılan nesnede `needs_confirmation` + `confirmation_reason` (türetilmiş yorumda, ham model çıktısında değil): Gemma türü düzeltti/emin değil, çok küçük maske (< %0,1), eşlenmemiş etiket, R-14 belirsiz eşleşme (Stüdyo revizyonunda), çizili ağaçsız yeşil alan, sözleşmede henüz olmayan tür, hibrit ile lejant türü çakışması. `hybrid.py` artık `final_sources.json` yazıyor (istem değişmedi). 10 yeni birim testi (test_legend.py).
- [x] Uçtan uca koşu `experiments/drawing_vocab/` (kodla çizilmiş sentetik görüntü; SAM 3.1 + gemma4:12b, sıcaklık 0, tohum 42; hibrit 48,6 s, lejant okuma 9,64 s, lejant SAM 18,2 s; sonra `ollama ps` boş). Koşu 1: 14 nesneden 7'si doğru türle, yeni türlerde 4/9 (Gemma'nın lejant kutuları kaymıştı). Koşu 1'e bakıldıktan sonra lejant çerçeveye oturtuldu ve semboller yerleşime göre eşlendi; aynı görüntüde koşu 2: 12/14 doğru tür, yeni türlerde 8/9, bulunanlarda ortalama kutu IoU 0,705, merkez hatası 0,351 m. Koşu 2 bağımsız test değil.
- [ ] Sınır: hassasiyet düşük (53 tahminden 41'i eşleşmedi; lejant sembolünü örnek alan SAM sorgusu özellikle kamp ateşinde her yeri buldu). Hibrit orman çayırı da içine alan tek dev kutu oldu ve onay istemedi (bölünmüş bölge kuralı açık iş). Yeni türler yalnız öneri; sözleşme ve Unreal tarafı R-19b (FEAT-003). Gerçek el çizimiyle ölçülmedi.

## Oynanabilir seviye, dünya görünümü, görünür test karakteri — 19 Kasım 2026 (R-16)
- [x] Oyun katmanı: isteğe bağlı üst düzey `route_m` (boş liste geçerli) iki aynada da; çizilen rota taş başlangıç pedi, her 8 m'de kontrol direği ve hedef işaretine dönüşüyor (hepsi çarpışmasız, nesne değil). Karakter rotanın ilk noktasında doğuyor; hedefe 1,5 m yaklaşınca motor bir kez `SketchGoal reached` yazıyor. Otomasyon testi `SketchWorld.MVP.GameLayer`.
- [x] Görünüm (hepsi çarpışmasız): nehir boşluğunda −0,5…−6 m su gövdesi, 200 m dış çim halka (boşluk yok), tohumlu CC0 çalı/çiçek/küçük kaya, evde kapı/pencere/baca, nehir ve göl kenarında kum şeritleri. Kule neden beyazdı: glTF içe aktarımı Castle Kit malzemelerini beyaz yer tutucuda bırakmıştı ve C++ gövdeyi açık gri `M_Stone` ile değiştiriyordu; `setup_visuals.py` (`mvp.ps1 -Action Visuals`) renk haritasını bağlıyor, `M_Stone` orta gri. `docs/ASSETS.md` tüm CC0 modelleri listeliyor.
- [x] Kroki 3 gerçek oyun testi görünüm değişikliklerinden sonra (1 koşu, PPO deterministik, ~15 s duvar): PPO ve el yazımı reaktif referans başarılı, 14,933 s, terrain_1 → bridge_1 → terrain_1 — önceki sonuçla (188f9cb) aynı; iki koşuda da `SketchGoal reached 15.17 s`. Kanıt: `experiments/playable_level/`.
- [x] Görünür test karakteri: Kenney Mini Characters `character-male-a` (iskelet + 32 animasyon, CC0) yalnızca kayıt ve oyun modunda çarpışmasız olarak takılıyor; animasyon hız ve zemine göre (idle/walk/sprint/jump/fall/die). Kapsül, CharacterMovement ve RL gözlemi değişmedi. Yeni videolar `experiments/rl_video_character/` (1 koşu, tohum 0): r2 geniş nehir düşüş 3,73 s, r3 düzeltilmiş köprü başarı 10,0 s — başsız sonuçlarla aynı.
- [x] "Kendin oyna": `pipeline.play_world` engellemeyen 1600×900 `-game` penceresi açıyor (`play_command` birim testi, kabuk yok, yalnız çıplak fixture adı). Duman koşusu: sahne r1 uygulandı, karakter takıldı, pencere düzgün kapatıldı; kimse klavyeyle oynamadı.
- [ ] Açık (stretch, başlanmadı): çizilen toplanabilir nesneler ve Kiroween gece teması.
- [ ] Sınır: eğri nehir/göl dilim basamakları kum şeritleriyle örtülüyor, kaldırılmadı; çim gürültü deseni uzaktan hâlâ seçiliyor; dünya başına tek görüntü ve tek oyun testi.

## Görünüm seçenekleri ve yeni çizilebilir türler — 19 Kasım 2026 (R-19b)
- [x] Sözleşme (C++ ve Python aynı kural ve mesaj): yeni türler çayır/tarla/kum bölgeleri ve yel değirmeni, su değirmeni, kuyu, kamp ateşi, çadır, fener, tezgâh; tür başına sabit `variant` listesi (zemin/çayır: lawn, meadow_flowers, dry_grass, autumn; orman: oak, pine, autumn, mixed; ev: wood, stone, brick; köprü: wood, stone; yol: dirt, cobble; kule: stone_square, hexagon). Listede olmayan değer izin verilen listeyle hata veriyor. Çarpışma kuralı spec'e yazıldı: değirmenler, kuyu, çadır, tezgâh kutu ile yolu keser; kamp ateşi, fener ve bölgeler çarpışmasız; seçenekler çarpışmayı değiştirmez.
- [x] Unreal: her seçenek farklı malzeme/model; 12 yeni CC0 model (`import_variants.py`). Otomasyon testi `SketchWorld.MVP.Variants`; Unreal testleri 7/7 geçti. Görüntüler ve grup kesitleri `experiments/variants/`.
- [x] Kroki 3 yalnız görünüm seçenekleri + çarpışmasız eklemelerle (1 koşu, PPO deterministik, 15,1 s): PPO ve reaktif referans başarılı, 14,933 s, aynı zeminler — önceki sonuçla aynı.
- [ ] Açık: çıkarım yeni türleri sahneye henüz yazmıyor (`legend.NEW_TYPES` öneri olarak kalıyor); Stüdyo seçim kartları (R-19c, FEAT-006). Ev seçenekleri yalnız duvar rengi; yeni nesnelerde `yaw_deg` yok. Fixture'lar elle yazıldı, çizimden çıkarılmadı.

## Canlı Unreal Editor senkronu — 19 Kasım 2026 (R-15)

- [x] C++ `ApplySceneJsonText` (revizyonu oluşturucunun revizyonuna göre yeniden temeller), `GetSyncSummary`, `ClearGenerated`. Editör seviyesinde üretilen aktörler `RF_Transient` ve `SketchEditorSync` etiketli; harita kaydedilse de içine yazılmaz. Yeni otomasyon testi `SketchWorld.MVP.EditorSync`; Unreal testleri 8/8, 0 hata (rapor 2026.11.19-12.09.42).
- [x] Araç keşfi ham olarak kaydedildi (`experiments/editor_live/artifacts/toolsets/`, 52 araç seti, 18,1 s). UE 5.8'in hazır araçlarından hiçbiri aktör UFUNCTION'ı çağıramıyor: `ObjectTools` yalnız özellik okur/yazar, `ProgrammaticToolset` betikleri `unreal` içe aktaramaz. Proje kendi araç setini kaydediyor (`unreal/SketchWorld/Content/Python`, `SketchWorldTools`); çağrı yine C++ oluşturucudan geçiyor, ham aktör üretilmiyor. Steering: `.kiro/steering/unreal-editor.md`.
- [x] `apps/world_mcp/editor_sync.py` + MCP araçları `sync_to_editor`, `capture_editor_view`. Doğrulama oluşturucuya güvenmiyor: `find_actors` + `get_label` sahne id'lerine eşit olmalı. Editör kapalıysa `error: editor_unavailable`. FakeEditor ile 5 yeni test; kiro_checks PASS (world_mcp 30 test, commit c0b7086; sonraki b80409d malzeme geri çekme için 2 test daha ekledi: 7 test, world_mcp 32).
- [x] Kanıt (bir çalıştırma, `editor_live_2`, 27,6 s): r1 8 aktör oluşturdu, doğrulandı (3,44 s). drawing_v3 a → b revizyonundan sonra r2: 3 güncellendi (nehir, ev ve kıyıları nehre bağlı arazi), 5 değişmedi, 8 aktörün adı aynı kaldı (3,49 s). Editörde oynatma (PIE) senkron dünyayı oynadı. Görüntüler motorun görünüm penceresinden. Rapor: [RESULTS.html](../experiments/editor_live/RESULTS.html).
- [x] İlk deneme bir hata buldu ve olduğu gibi saklandı (`attempt1_pie_played_baseline/`): PIE senkron dünya yerine `baseline.json` yüklüyordu. Düzeltildi; -game ve RL koşuları eskisi gibi baseline yükler.
- [ ] Yeni araçlar bu oturumda Kiro ajanına görünmedi (IDE eski sunucu sürecini çalıştırıyor, `inspect_world` "Not connected" döndü). `sync_to_editor`/`capture_editor_view` betikli bir stdio MCP istemcisiyle çağrıldı; bu Kiro ajanı değildir. IDE'de MCP sunucusu yeniden başlatılınca Kiro oturumu tekrarlanmalı.
- [x] (entegrasyon adımı, 19 Kasım akşam) Kullanıcı sunucuyu IDE'de yeniden bağladıktan sonra Kiro workflow ajanı araçları kendisi çağırdı (`experiments/kiro_mcp_session/`, her biri 1 koşu, seed 0): `create_world` (drawing_v3_a), `sync_to_editor` doğrulandı (0 oluşturuldu, 2 güncellendi, 6 aynı, 3,505 s), `capture_editor_view` motor görüntüsü, `run_playtest(both_jump)` çizilen rotada ppo_jump 1/1 ve reactive_jump (referans, RL değil) 1/1, 10,933 sim s, köprü geçildi. IDE araç listesinde 12 araç vardı: `train_on_level` ve `run_playtest` `runs`/`seed` yoktu; çok koşulu test için sunucu IDE'de bir kez daha yeniden başlatılmalı. Level Doctor oturumu hâlâ açık.
- [x] (ek, R-04) Editörde elle yapılan malzeme değişikliği dünya deposuna çekiliyor (`pull_editor_edits`, MCP aracı, Level Doctor: onay ister). Bir çalıştırma (`editor_pull`, 28,7 s): house_1 gövdesi Unreal MCP ile M_Stone yapıldı, önizleme tek öneri verdi (brick → stone), uygulama `record_manual_edit` kaydetti. drawing_v3 a → b revizyonu ve senkrondan sonra editörden okunan malzeme hâlâ M_Stone, aktör aynı. Yalnız katalog malzemeleri; taşıma/ölçek ve katalog dışı malzemeler çekilmez.
- Sınır: bir çalıştırma, tek dünya; senkron bir oyun testi değildir. Editörde elle yapılan taşıma/ölçek değişiklikleri depoya yazılmaz; aktörler geçici olduğu için editör kapanınca kaybolur.



## Ürün test karakteri: zıplama ve çok koşulu rapor — 19 Kasım 2026 (R-17)
- [x] Playtest kontrolcüleri: `ppo_jump` (öğrenilmiş BC+PPO, zıplayabilir, donmuş), `reactive_jump` (elle yazılmış referans + zıplama kuralı, RL değil), `both_jump`. `both` eskisi gibi ppo + reactive ve MCP varsayılanı. result.json koşu başına `jumps` ve `jump_policy_sha256` içeriyor. Yeni fikstür `gap_bridge.json` (60×40 m, 10 m nehir, 1,6 m boşluklu iki köprü, kodla yazıldı). `bridge_crossings` artık başka bir köprü tablasını kara saymıyor.
- [x] Gerçek oyun testleri (`experiments/rl_product_jump`, 12 iş, kontrolcü başına 1 deterministik koşu, seed 0, 140,5 s): 4 çizim dünyasında ppo ve ppo_jump başarılı; gap_bridge'de yürüyen ppo düştü, ppo_jump 1 zıplamayla geçti. Kural (her çizim dünyasında ppo_jump ≥ ppo) sağlandı → Studio `both_jump` kullanıyor.
- [x] Playtest raporu v2: `run_playtest(runs=1..20, seed=0)`; koşu 0 rota başlangıcında, diğerleri 0,5 m içinde seed'li başlangıçta. Kontrolcü başına özet: k/N ("k/N koşu, seed s"), düşme, zaman aşımı, başarılı koşuların medyan/min/maks süresi, zıplama, düşme noktaları (son zemin + düşülen varlık). Haritada kırmızı X. Studio 10 koşu çalıştırıyor ve kontrolcü başına kart gösteriyor. world-tools ve level-doctor güncellendi. Yeni testler: kontrolcü adları, eksik zıplama politikası, kontrolcü açılımı, zıplama kuralı, gap köprü geçişi, runs=1 uyumu, seed belirlenimliliği, özet hesabı.
- [x] Kanıt (`experiments/playtest_report_v2`, 10 koşu/kontrolcü, seed 0, 63,3 s + 30,1 s): drawing_3 r1 10/10 ve 10/10; drawing_rev_b r2 ppo_jump 6/10, reactive_jump 5/10 (yürüyen ppo ve reactive 0/10, hepsi batı kıyısında köprüye çıkmadan düştü); r3 (köprü 24,5 m) 10/10 ve 10/10; gap_bridge zıplayanlar 10/10, yürüyen ppo 5/10, reactive 7/10. Rapor: [RESULTS.html](../experiments/playtest_report_v2/RESULTS.html).
- [x] (isteğe bağlı) "Bu seviyede eğit": donmuş zıplama politikasının kopyası drawing_rev_b r2'de 65.536 adım ince ayarlandı (~155 s). Aynı 10 başlangıçta ppo_jump 6/10 → 9/10; ürün iş koduyla yapılan ikinci eğitimde de 6/10 → 9/10. Ölçülen k/N arttığı için MCP aracı `train_on_level` ve `run_playtest(controller="both_level", level_job=...)` olarak eklendi; Studio arka ucu `pipeline.train_on_level`. Etiket: aynı dünyada eğitildi ve test edildi, genelleme değil. Donmuş dosya değişmedi.
- [ ] Studio'da "Bu seviyede eğit" düğmesi (FEAT-006 arayüz işi).
- Sınır: k/N yalnız o dünya, rota ve 10 başlangıç için; genel başarı oranı değil. Başlangıç yönü değiştirilmiyor (reset komutunda yaw yok; kontrolcü girdileri dünya eksenlerinde). Zıplayıp suya düşen koşuda düşme noktası kalkış noktasıdır.
- [ ] **Ertelendi: yalnız hedefi bilen keşif deneyi** (`experiments/rl_goal_explore/`, plan 19 Kasım). Test karakteri yalnız hedefi bilir; çizilen rota çok kısa bir köprüden geçerken ikinci, iyi bir köprü olan dünyalarda rota izleyici yapı gereği başarısız olur. Tasarım: GoalEnv (hedefe uzaklık üzerinden ilerleme ödülü, aynı 31 sensör gözlemi ve 3 eylem), `policy_bc_ppo.zip`'ten başlar; eğitim rng'si üzerinde pilot; test seti seed 940000..940039 eğitimden önce yazılır ve hash'lenir, bakıldıktan sonra tekrar kullanılmaz; 3 tohum × 262.144 adım; referanslar: çizilen rotayı izleyen `reactive_jump` ve elle yazılmış hedef odaklı reaktif (doğrudan hedefe, sonra kıyı izleme). Yalnız başarı sayısı kesin olarak daha yüksekse "referansı geçti" denir. Kullanıcı onayıyla (19 Kasım) RL ürün özelliği olarak sunulduğu için ertelendi.

## Tek ekran Stüdyo, kullanıcı seçimleri ve teslim belgeleri — 19 Kasım 2026 (R-18, R-19c, R-07, R-08)
- [x] R-18 Stüdyo tek ekran ve İngilizce öncelikli: üstte adım çubuğu (Çiz → Yorumla → Dünya → Test → Geliştir, o anki adım yanıyor), solda çizim + nesne listesi (seçilen nesne çizimde sarı halkayla vurgulanıyor), ortada 916 px dünya görünümü (Unreal render / RL videosu / editör görüntüsü / test haritası sekmeleri), sağda nesne paneli (tür, boyut, yükseklik, açı, malzeme, görünüm, geometri, tam kaynak) ve laboratuvar defteri, altta revizyon zaman çizelgesi (her revizyona test rozeti). EN varsayılan, başlıkta EN/TR anahtarı. "Built with Reflex" rozeti `show_built_with_reflex=False` ile gizli.
- [x] Stüdyoya bağlananlar: kıvrımlı nehir ve sınır çokgenleri çizimde; belirsiz kimlik eşleşmeleri (R-14) listeleniyor ve "Eşleşmeleri kontrol ettim" işaretlenmeden yama uygulanmıyor; yürüyen/zıplayan test karakteri seçimi (varsayılan both_jump); "Unreal Editor'de göster" (editör kapalıysa nedeniyle devre dışı); "Kendin oyna"; "Düzeltme öner" ayrıca Kiro ajanı için eşdeğer `apply_scene_patch` çağrısını gösteriyor (Stüdyo ajanı çalıştırmıyor).
- [x] R-19c insan onayı: yorumdan sonra "Senin seçimlerin" kartları (zemin: çimen / çiçekli çayır / kuru ot / sonbahar; orman, ev, köprü, yol, kule). Küçük resimler `variants_v1` test sahnesinin gerçek Unreal Editor görüntüleri (`apps/studio/make_thumbnails.py`, 15 editör yakalaması + 2 kule için -game render kesiti, sha256'lar `assets/variants/thumbnails.json`). "Onayın gerekiyor" listesi (R-19a bayrakları turuncu "?" ile çizimde): onayla / türü değiştir / sil; "Dünyayı oluştur" açık kalıp onaylanmamış sayısını gösteriyor.
- [x] Seçimler kullanıcı geçersiz kılması: `world_store.OVERRIDABLE` artık `variant` içeriyor, `record_manual_edit(..., source="user_choice")` kaynağı `override_sources.json`'a yazıyor, çakışma kuralı R-04 ile aynı. Birim testleri: `test_server.py` (seçim revizyon yamasında korunuyor, `variant` değiştiren yama çakışma veriyor) ve `apps/studio/test_pipeline.py` (3 yeni test). kiro_checks: 37 sahne (Content/Scenes içindeki git-ignored `studio_*.json` çalışma sahneleri dahil, o makinedeki sayım; izlenen fixture o sırada 22), 120 test, PASS.
- [x] Chromium doğrulaması `apps/studio/validate_ui4.py` (tek koşu, Stüdyo :3017'de yeniden başlatıldı, editör açık): 15/15 kontrol, sayfa hatası yok, 87,3 s. Kodla çizilmiş v3-A → CV → orman onaylandı → zemin "sonbahar" (oluşturmadan önce) ve orman "çam" (oluşturduktan sonra) → render sahnesinde ikisi de var → test r1 (both_jump, 10 koşu, seed 0) PPO 10/10, referans 10/10 → editör senkronu doğrulandı → v3-B revizyonu: belirsiz eşleşme yok, iki seçim "korundu" diye listelendi → test r2 10/10 ve 10/10 → zaman çizelgesinde iki rozet → TR anahtarı. Eski `validate_ui.py`, `ui2`, `ui3` önce TR'ye tıklıyor ve geçiyor (her biri tek koşu).
- [x] Bulunan ve düzeltilen: 345–358. satırlardaki Türkçe harfler daha önceki bir PowerShell yazımında '?' olmuştu; satırlar UTF-8 ile geri yazıldı (her satırın ASCII dışı harfleri '?' yapılınca eski satırla birebir aynı olduğu kontrol edildi).
- [x] Belgeler: README ("What it does", Stüdyo ölçümü, "Prior work" Sketch2Scene arXiv 2408.04567 ve farkı, "Known limits"), `docs/KIRO.md` (12 spec, 8 steering, 4 hook, iki MCP sunucusu, gece iş akışı, MCP oturumunun dürüst etiketi), `docs/DEMO_SCRIPT.md` (gerçek artefaktlara dayanan yeni çekimler), `product.md` "Current state", toplu rapor `experiments/report_v3/RAPOR.html` (Türkçe, görüntüler gömülü, sayılar JSON'dan).
- [x] Karma kontrolü `experiments/report_v3/hash_check.json`: 87f53db'de experiments/ altında izlenen 537 dosya, 0 uyuşmazlık; `git diff --name-status 87f53db HEAD -- experiments/` 495 girdi, hepsi 'A' ve yalnız yeni klasörlerde.
- [ ] Açık: Level Doctor özel ajanıyla IDE'de gerçek bir oturum (sketch-world MCP sunucusu IDE'de yeniden başlatılmalı; gece iş akışı ajanı yeni araçlara bağlanamadı).
- [ ] Açık: gerçek el çizimi + telefon fotoğrafıyla uçtan uca ölçüm ve demo videosu (kullanıcı gerekiyor; next-phase sırasıyla en sonda).
- [ ] Açık (esnek hedef, yapılmadı): çizilen toplanabilir nesneler ve Kiroween gece teması; yalnız hedefle keşif RL deneyi; Stüdyoda "bu seviyede eğit" düğmesi; çizim görüntüsüne tıklayarak seçim (şimdilik listeden); belirsiz eşleşme onayı ve "düzenlemelerimi koru" yolu Chromium'da denenmedi (v3 a → b revizyonunda belirsiz eşleşme ve çakışma yok).
- [ ] Sınır: kare kule editör yakalamasında görünmüyor (gölgesi görünüyor, nedeni araştırılmadı); iki kule kartı -game render'ından kesit. Revizyondan sonra solda hâlâ ilk çizim duruyor (nesne listesi ve panel güncel dünyayı gösteriyor).

## İnceleme düzeltmeleri — 19 Kasım 2026 (iterasyon 2; R-12, R-13, R-15, R-16, R-17)
- [x] R-12/R-13 revizyon: yeni çizimde nehir düz ↔ kıvrımlı değişirse ya da orman/göl sınırı eklenir/kaldırılırsa `revision.diff` artık `update.set` (path_m + width_m / outline_m) veya `update.unset` üretiyor; eşleşmeye `shape_change` ("straight → curved" vb.) ve `needs_confirmation` yazılıyor; Stüdyo bunu `revision_plan.json` eşleşmelerine ve revizyon yorum sahnesindeki nesneye (neden metniyle) yazıyor. `WorldStore.patch` `unset` kabul ediyor (yalnız path_m, width_m, outline_m) ve sahne v3 alanı kullanırsa `schema_version`'ı 3'e çıkarıyor (sonuçta `schema_version` önce/sonra). Önceden düz → kıvrımlı yanlış genişlikte düz şerit oluyordu, kıvrımlı → düz ve şema 2 dünyaya sınırlı göl eklemek tüm yamayı reddediyordu. Yeni testler: `test_revision.py` 4, `test_server.py` 3 (elle yazılmış sahneler; gerçek yeniden çizilmiş nehirde denenmedi).
- [x] R-15 `capture_editor_view` artık editörün hangi dünyayı tuttuğunu motorun kendi kaydından kontrol ediyor: yeni UFUNCTION `GetEditorSyncDocument` + editör aracı `get_sync_document`; son senkron belge (yeniden numaralanan revizyon alanları hariç) dünya sahnesiyle karşılaştırılıyor, sonuç `editor_check.shows_world`; farklıysa uyarı dönüyor (yakalama reddedilmiyor). FakeEditor testi 1. Canlı kontrol (yeniden açılan editör, tek koşu): senkrondan önce `shows_world` false; drawing_rev_b senkronundan sonra (7 aktör oluşturuldu, doğrulandı, 2,28 s) true; aynı anda drawing_3 için false.
- [x] R-16 "Kendin oyna"/PIE doğma noktası: rota başlangıcı suda (köprü dışında) ya da evin içindeyse Unreal kıyıdaki eski doğma noktasını kullanıyor (`ASketchWorldBuilder::IsBlockedStart`, playtest `start_problem` ile aynı su/ev kuralı); `pipeline.play_world` sorunu günlüğe yazıyor. RL sıfırlamaları kendi doğrulanmış başlangıcını veriyor, değişmedi.
- [x] C++ negatif testler: `SketchWorld.MVP.ContractNegatives` (nehir path_m şema 2 / artmayan y / kenara değen, evde path_m, evde outline, şema 2'de outline, kısa ve dünya dışı outline, dünya dışı ve tek noktalı route_m; hepsi Python aynasıyla aynı mesaj) ve `SketchWorld.MVP.RouteStartSpawn`. Build exit 0, Test exit 0: 10 test, 0 hata (önceden 8; ImportRevisionAndPreservation'daki 1 uyarı eskiden beri beklenen).
- [x] R-17 "Bu seviyede eğit" yeni seed'de: aynı seviye politikası (iş 6dffcc29, hash eşit kopya) drawing_rev_b r2'de seed 1 ile 10 koşu (gerçek Unreal, NullRHI, iş 11,7 s): donmuş ppo_jump 9/10, ince ayarlı kopya 9/10. Seed 0'daki 6/10 → 9/10 artışı burada tekrarlanmadı. Seed 1 de eğitimin 0,5 m başlangıç diskinden: aynı dünyada dağılım içi kontrol, genelleme değil. `experiments/level_fresh_seed/` (README, RESULTS.html).
- [x] Üzerine yazılan eski Stüdyo doğrulama kanıtı (`apps/studio/validation/0_empty.png`…`8_rl_video.png`, `ui_text.txt`, `ui2_text.txt`) 87f53db'den değişmeden `apps/studio/validation/before_ui4_87f53db/` içine geri kondu (git blob hash'leri aynı).
- [x] product.md: ev yüksekliği notu "Working"den "Weak"e taşındı (tek gerçek koşuda öneri çıkmadı). `apply_scene_patch` açıklamasına `variant` ve `unset` eklendi. kiro_checks sahne sayısını izlenen fixture ve çalışma sahnesi olarak ayrı yazıyor: bu makinede 39 = 22 izlenen + 17 `studio_*.json`.
- [x] kiro_checks PASS: 22 izlenen fixture + 17 çalışma sahnesi, 0 sorun; route_lab 14, world_mcp 46, sketch_to_world 42, studio 5, imagegen_probe 8, rl_path 5, rl_sensor 4, sketch_revision 4 = 128 test.
- [x] Biçim değişikliği bayrağı artık Stüdyoda yamayı engelliyor (R-28 çalışmasında, aşağıya bak).
- [ ] Sınır: `capture_editor_view` farklı dünyada uyarı veriyor ama görüntüyü yine kaydediyor.

## Açık renkli Frankenstein laboratuvarı Stüdyo teması — 19 Kasım 2026 (R-28; gece incelemesinin düşük notları)
- [x] R-28 kullanıcı kararı: Frankenstein teması ama açık, çok koyu değil. Soluk laboratuvar kâğıdı zemin (`#f7f3e8`, ince ızgara), laboratuvar yeşili vurgular, cıvata grisi, biraz elektrik mavisi. Süs olarak: her kartta dikiş çizgisi ve dört perçin, adım çubuğunda etkin adımda şimşek simgesi, uygulama başlığı ve bölüm başlıklarında Grenze Gotisch yazı tipi (SIL OFL 1.1, `apps/studio/assets/fonts/`, lisans `docs/ASSETS.md`). Gövde metni, tablolar ve sayılar düz yazı tipinde kaldı. Radix "grass" düğmeleri `#2f6b3a`'ya koyulaştırıldı (beyaz yazı 3,03:1 idi).
- [x] Başlıkta "parçalardan dikildi": CV, SAM 3.1, Gemma 4, Unreal 5.8, PPO, Kiro MCP dikişli parçalar; adımı çalışırken mavi nabız, bu oturumda gerçek sonuç verince yeşil yanıyor. Kiro MCP, Unreal Editor'ün MCP sunucusu üzerinden aktarımdan sonra yanıyor; ipucu Stüdyonun Kiro ajanını çalıştırmadığını söylüyor. Mavi "çalışıyor" hâli ekran görüntüsünde yakalanmadı.
- [x] Yerleşim: Yorum paneli sol sütuna taşındı; ortada dünya görünümü (görüntü en çok 430 px), tam genişlikte Dünya paneli, yan yana Test | Geliştir. Adım çubuğu tıklanınca o panele kayıyor. Test tablosu çevrildi (her test karakteri bir sütun, her ölçü bir satır). Görünüm kartları 72 px, etiketler tek satır. Boş dünya görünümü yerine bir sonraki adımı söyleyen kutu.
- [x] Veri ve davranış değişmedi: aynı `pipeline.py` çağrıları, aynı etiketler (öğrenilmiş PPO / elle yazılmış referans, RL değil; örneklerin hiçbiri gerçek el çizimi değil).
- [x] Chromium doğrulaması `apps/studio/validate_ui5.py` (validate_ui4 akışı + EN ve TR'de R-28 ölçümleri: zemin parlaklığı, başlık yazı tipi, şimşek, parçalar, sayfa yüksekliği ve panel başları, tablo kırpılması ve başlık satırları, etiket satırları, ilk adım kutusu, görünür her etkin metinde WCAG AA karşıtlığı). Tek koşu her biri, 1600 × 1000, editör açık. Önce (dcf43f9'un değişmemiş arayüzü, oturum a6e511f9dd, `apps/studio/validation/r28_before_20261119/`): 16/30 kontrol, 89,3 s. Sonra (oturum cd836e2fba, `apps/studio/validation/r28_after_20261119/`): 30/30 kontrol, EN ve TR'de sayfa hatası yok, 90,3 s; r1 ve r2 PPO 10/10, referans 10/10 (both_jump, 10 koşu, seed 0); editör senkronu doğrulandı.
- [x] Ölçülen fark (ilk testten sonra): sayfa 2.437 → 1.923 px; Dünya paneli başı 1.458 → 738 px, Geliştir 2.063 → 1.311 px; "jumps" sütunu kesikti → panel içinde, yatay taşma yok, başlık en çok 2 satır; iki satıra bölünen etiketler ("Flower meadow", "Cobblestone", "Arnavut kaldırımı") → yok; boş görünüm 320 px "Nothing here yet." → 126 px ilk adım kutusu; AA altı metin (boş sayfa / r2 sonrası) 24/63 ve 4/191 → 0/65 ve 0/192. Satır sayımı iki koşu arasında yükseklikten gerçek satır kutularına geçti (öncekinin 5 başlık satırı dolguyu da sayıyor; ekran görüntüsünde 4).
- [x] Gece incelemesi düşük not 1: seed 1 başlangıçları "taze" değil; 0. koşu her seed'de kaydırılmamış rota başlangıcı. `experiments/level_fresh_seed/README.md`, `report.py` (RESULTS.html yeniden üretildi, artifacts değişmedi), README ve product.md: "9 yeni başlangıç + rota başlangıcı", iki seed birlikte 20 koşu, 19 farklı başlangıç.
- [x] Not 2: `.kiro/steering/scene-contract.md` doğma kuralı güncellendi (rota başlangıcı suda ya da evdeyse kıyıdaki varsayılan doğma noktası, `IsBlockedStart`).
- [x] Not 3: `plan_revision` biçim değişikliklerini `revision_plan.json` içinde `reshaped` olarak yazıyor; Stüdyo bunları listeliyor ve "Eşleşmeleri ve şekil değişikliklerini kontrol ettim" işaretlenmeden "Yamayı uygula" kapalı.
- [x] Not 4: `apps/studio/test_pipeline.py` +2 test: `play_world` sudaki rota başlangıcını günlüğe yazıyor (oyun penceresi açılmadan, Popen taklit), `plan_revision` düz → kıvrımlı nehri `reshaped` ve neden metniyle işaretliyor (boyanmış sentetik harita). kiro_checks PASS: 22 izlenen + 27 çalışma sahnesi (bu makinede), 0 sorun; route_lab 14, world_mcp 46, sketch_to_world 42, studio 7, imagegen_probe 8, rl_path 5, rl_sensor 4, sketch_revision 4 = 130 test.
- [x] `docs/KIRO.md`: gece iş akışı (iş akışı oluşturucu → planlayıcı → 6 özellik kodlayıcısı → bağımsız anlamsal gözden geçirenle düzeltme/inceleme döngüsü → push; 87f53db..84221a4 = 43 commit), gözden geçirenin yakaladıkları (1. tur 9 bulgu, CHANGES_REQUESTED; 2. tur APPROVED, 4 düşük not), Level Doctor özel ajanı, iki MCP sunucusu yan yana (sketch-world ve Unreal Editor 5.8 `ModelContextProtocol` :8001 + proje araç seti `SketchWorldTools`).
- [ ] Açık: Stüdyodaki biçim değişikliği kapısı Chromium'da denenmedi (v3 a → b revizyonunda biçim değişikliği yok); yalnız `reshaped` listesi birim testli. Başlık parçalarının mavi "çalışıyor" hâli ve SAM 3.1 / Gemma parçalarının yanması bu doğrulama akışında görülmedi (Hızlı CV, Gemma çağrısı yok).
- [ ] Açık: 1. inceleme turunun kendi `review.md` dosyası 2. turda üzerine yazıldı; depoda 2. tur metni var (1. tur bulguları ve kapanışları orada listeli).

## Canavar laboratuvarı arayüzü — R-29 (20 Kasım 2026)
- [x] Kullanıcı kararı (19 Kasım): R-28 arayüzü Frankenstein'a benzemiyor ve çok karışık; açık tema kalsın. Faz 1'de üç tasarım (A, B, C) gerçek kayıtlarla 1600 × 1000 maket olarak çizildi; kullanıcı karışımı seçti (M): B'nin canavarı, A'nın açık fayanslı laboratuvarı ve bakır borulu adım ampulleri, C'nin geçiş göstergesi; C'nin koyu duvarı yok. Maketler `docs/design/ui_concepts_r29/m_*.png`, gereksinim `.kiro/specs/next-phase/requirements.md` R-29.
- [x] Ortak tasarım dosyaları (`b2e5bf8`): Creepster, Fredoka, Patrick Hand (SIL OFL 1.1, `apps/studio/assets/fonts/`, kaynakla sha256 aynı), `apps/studio/assets/lab/` içinde `lab.css` ve bu depoda çizilmiş `monster.svg`, `head.svg`, `bolt.svg`, `gauge_dial.svg`. Lisanslar `docs/ASSETS.md`'de; Grenze Gotisch (R-28) kaldırıldı (`7653c39`).
- [x] Saf yardımcılar `pipeline.playtest_verdict` ve `pipeline.bridge_sketch` (yalnız eklenen satırlar); `apps/studio` 15 birim testi geçti, 5'i yeni `VerdictTest`.
- [x] Stüdyo dört adım (`e4f91b2`): Çiz / Can ver / Test et / Düzelt ampulleri, solda parçaları teknolojiler olan canavar (el = çizimin, gözler = bilgisayarlı görü, beyin = Gemma 4 + SAM 3.1, kalp = Unreal Engine 5.8, bacaklar = PPO karakteri, kollar = Kiro MCP araçları), sağda tek ekran, konuşma balonunda düz cümle, tek ana düğme, kapalı "Laboratuvar notları" (tüm ileri ayarlar, tablolar, zaman çizelgesi, inceleyici). EN/TR duruyor. Ölçülen 24 durumun hepsinde sayfa 1000 px, ekran başına tam bir ana düğme, kapı dışında kapalı düğme yok; 25 karşıtlık durumunda AA altı metin 0.
- [x] `apps/studio/validate_ui6.py` (`ecdde58`, 20 Kasım 07:43, tek koşu, Chromium 151.0.7922.34, editör açık): 34/34 kontrol, EN ve TR'de 0 sayfa hatası, 177,0 s. A bölümü (oturum `31f4cbd890`, çizim v3-A → v3-B): r1 ve r2 ppo_jump 10/10, reactive_jump 10/10; editör senkronu doğrulandı (0 eksik, 0 fazla). B bölümü (oturum `0f37a1a165`, çizim 2 → 2-B): r1 10/10 ve 10/10; r2 ppo_jump 0/10, reactive_jump 0/10 (balon: "The tester fell into the river. 0 of 10 runs crossed.", endişeli yüz, kırmızı bacaklar); Stüdyo düzeltmesi `bridge_1` 13,5 → 23,5 m; r3 10/10 ve 10/10. Hepsi both_jump, kontrolcü başına 10 koşu, seed 0, 0,5 m başlangıç kaydırması. `validate_r20.py` yeni arayüzde 12/12, 0 sayfa hatası, 22,1 s (oturum `ec40807338`). Ekran görüntüleri `apps/studio/validation/r29_after_20261120/` ve `r20_r29_20261120/`.
- [x] Kayıtlı demo aynı tasarımda (`7653c39`, `39fc959`): 9 kayıtlı adım 4 ampulün altında, adım başına tek ekran, balon JSON işaretçilerinden doluyor, Düşüş ve Yeniden test adımlarında geçiş göstergesi, tek "Next" düğmesi; koşu kimlikleri, tarihler, işaretçiler ve tüm sonuç kartları Laboratuvar notlarında; "Recorded demo" bandı hep görünür. `demo` 17 birim testi geçti; `demo/validate_demo.py` 202/202 kontrol, 0 sayfa/konsol/istek/HTTP hatası, 7,8 s, `7653c39`'dan kuruldu. Gösterge değerleri kayıtlardan (10 koşu, seed 0): Düşüş yürüyerek ppo 0/10, reactive 0/10 (iş `5a1a7d38`), zıplayarak ppo_jump 6/10, reactive_jump 5/10 (iş `db7f9b5d`); Yeniden test 10/10 ve 10/10 (iş `bc13ea0a`).
- [x] Belgeler: R-29 gereksinimi ve görevleri (gerçek sonuçlarla), `docs/ASSETS.md` yazı tipleri ve kendi çizimlerimiz, product.md, kök README. kiro_checks PASS; `git diff --stat ec3fa9a -- experiments/` boş.
- [ ] Sınır: her doğrulama tek koşu, bu makinede; tüm girdiler kodla çizilmiş sentetik çizimler (el çizimi ya da telefon fotoğrafı yok); demo yalnız İngilizce.
- [ ] Sınır: Stüdyo köprü düzeltmesini kendisi hesaplayıp uyguluyor, Kiro ajanını çalıştırmıyor (Kiro için MCP çağrısı Laboratuvar notlarında yazılı); demodaki drawing_rev_b r3 düzeltmesini betikli döngü uyguladı.
- [ ] Sınır: sarı "çalışıyor" hâli ekran görüntüsünde yok; beyin (Gemma 4 + SAM 3.1) Hızlı CV akışında hiç yanmadı; kollar yalnız Unreal Editor MCP senkronundan sonra yanıyor, B bölümünde senkron olmadığı için gri kaldı; bu yüzden maketteki her parçası yanık canavar hiçbir koşuda görülmedi; belirsiz eşleşme / biçim değişikliği kapısı bu koşuda denenmedi.

## Köprü uzunluğu — R-20 (19 Kasım 2026)

Kullanıcı gözlemi: üretilen köprüler genelde kısa çıkıyor, nedeni bilinmiyordu. Deney: `experiments/bridge_length_r20/` (README, Türkçe `RESULTS.html`, ham çıktılar `artifacts/before|after/`). Girdiler: 12 kodla çizilmiş sentetik çizim (el çizimi değil), 2 kayıtlı hibrit çıktı (yeniden çalıştırılmadı), 22 izlenen fikstür; her ölçüm tek koşu, 0,05 m adım; gerçeği iki kıyıya ulaşan 29 köprü.

- [x] Önce ölçüm (düzeltmeden önce), adım adım: çıkarım (A), sahne JSON / 2D ön kontrol (B), Unreal yapımı (C: çarpışma ve görünen üst yüzey). Unreal ölçer `SketchBridgeProbe` + `SketchWorld.R20.BridgeMeasure` (`mvp.ps1 -Action BridgeMeasure`).
- [x] Bulgu: köprüyü Unreal yapımı kısaltıyordu, ama yalnız görünüşte. "Motor görünür / motor çarpışma" 29/29 köprüde sapıyordu, medyan −6,8 m (−12,8 … −3,8 m). Çarpışma sahne uzunluğuna bir adım içinde eşitti (0/29). Çıkarım yalnız 1/29'da 0,25 m'den fazla kaybediyor (drawing 3: 14,812 / 15,2 m). Karada güverte üstü (z 0) zeminle aynı düzlemdeydi ve nehrin kum şeritlerinin altında kalıyordu: 29/29 köprüde karada görünen güverte 0,0 m.
- [x] Düzeltme (Unreal, `4c57409`): güvertenin tamamına çarpışmasız görsel üst yüzey (üstü z 0,03 m, zeminin ve 0,012 m kum şeritlerinin üstünde); çarpışma değişmedi. Yeni otomasyon testi `SketchWorld.MVP.BridgeDeckEnds`; Build çıkış 0, Test çıkış 0, 11 test, 0 başarısız.
- [x] Tek köprü kuralı (`8d83753`, `c888c93`): `bridge_checks` yaw'ı hesaba katıyor, `bank_margin_m` 1,0, `proposed_length_m` = iki kıyıya en az uzunluk + 2 × 1,0 m, `end_short_of_bank` (pay güverte ekseni boyunca; 10° eğik 2-B uzatması x'te 0,985 m olduğu için yeniden işaretleniyordu, düzeltildi). CV ve hibrit çıkarım kısa köprüyü `bridge_end_short_of_bank` ile işaretliyor, öneriyi `provenance.bridge_end_check` içine yazıyor; köprü asla kendiliğinden uzatılmıyor.
- [x] Kullanıcı seçimi: `size_m` yalnız köprüde ve yalnız `source="user_choice"` ile geçersiz kılınabiliyor, kaynak bilgisi `override_provenance.json` / `inspect_world.user_override_provenance`. Stüdyoda derlemeden önce "İki kıyıya uzat (P m)" düğmesi; temel revizyon çizilen boyu tutuyor, uzatma kullanıcı seçimi. `plan_revision` temele göre karşılaştırıyor: aynı çizim seçimi koruyor, yeniden çizilen boy çakışma veriyor. "Düzeltme öner" artık `proposed_length_m` kullanıyor (+5 m değil). Değişiklik olmayan planda "Yamayı uygula" hata veriyordu; artık `no_change` dönüyor.
- [x] Sonra ölçüm: aynı düzlem 29/29 → 0/29; iki ucu da karada görünen köprü 0/29 → 29/29 (drawing v3-B görünür 8,0 → 13,55 m, çarpışma 13,95 m). Kalan görünür-çarpışma farkı 8/29, medyan −0,2 m, en çok −0,5 m; hepsinin üstünde rota işareti var (çarpışmasız oyun katmanı). Uzatılmış 2-B'de doğu ucunun 1,8 m'si çizilmiş yolun altında.
- [x] Gerçek oyun testleri (both_jump, 10 koşu, seed 0; reactive_jump elle yazılmış referans, RL değil), önce → sonra: drawing_3 `79ce8dc0…` → `402fb79a…` 10/10 → 10/10 (iki denetleyici); drawing_v3_a `b936cff6…` → `ad7eeb64…` 10/10 → 10/10; gap_bridge `71109f98…` → `e0f9a219…` 10/10 → 10/10; 2-B çizildiği gibi `cd0a7adf…` → `b9447d5c…` 0/10 → 0/10 (kendiliğinden uzatılmıyor); 2-B, uzatma önerisi `measure.py` tarafından kullanıcı adına kabul edilerek (betikle kabul, bir kişi seçmedi; 23,484 m) `bd2113d1…` ppo_jump 10/10, reactive_jump 10/10.
- [x] Stüdyo Chromium doğrulaması: `validate_ui5.py` 30/30, sayfa hatası yok (`apps/studio/validation/r20_ui5_20261119/`, oturum 76ac93cadc); yeni `validate_r20.py` 12/12, sayfa hatası yok (`apps/studio/validation/r20_20261119/`, oturum 46923545ef): 2-B işaretlendi, düğmeye betik bastı ve 13,541 → 23,484 m uzatıldı, temel 13,541 m, etkin 23,484 m, aynı çizimle revizyondan sonra korundu.
- [x] Belgeler aynı kuralı söylüyor: `world-tools.md`, Level Doctor, `docs/KIRO.md`, MCP ve Stüdyo README'leri, sahne sözleşmesi, `tasks.md`. Testler: kiro_checks PASS, 142 test (world_mcp 53, sketch_to_world 45, studio 9).
- [ ] Açık: yalnız sentetik girdiler, her ölçüm tek koşu, uzatma tek sahnede tek seed ile denendi. Rota işaretleri bazı güvertelerin 0,5 m'sini örtüyor. Level Doctor özel ajanı hâlâ bir IDE oturumunda çalıştırılmadı.

## Kayıtlı tarayıcı demosu — R-27

Amaç: Unreal 5.8, 16 GB GPU, SAM ya da Ollama kurmadan jürinin tüm döngüyü tarayıcıda tıklayarak görmesi. R-23 kararı: kayıtlı tarayıcı demosu + açık depo + demo videosu (nedeni: çoğu jüri üyesinde UE 5.8.4, 16 GB GPU, kapılı SAM 3.1 ağırlıkları ve Ollama yok; paketli Windows yapısı da GPU ister; kayıtlı koşulardan kurulan statik site her tarayıcıda açılır ve her sayı ham dosyaya bağlanır).

- [x] `demo/` statik site: `manifest.json` 9 adım (Çiz, Yorumla, Onayla ve seç, Dünya, Test, Revizyon, Düşüş, Kiro düzeltmesi, Yeniden test), 28 kayıt dosyası, 65 sonuç. Her sonuç kayıtlı bir dosyadan JSON işaretçisiyle okunuyor, elle yazılmış sayı yok; her sonucun yanında koşu kimliği (iş kimliği, Stüdyo oturumu, dünya revizyonu ya da model kimliği) ve kayıt tarihi (dosyanın içindeki zaman damgası ya da dosyayı ekleyen commit'in tarihi, üst sınır olarak). Etiketler: çizimler kodla çizilmiş sentetik, el çizimi değil; ppo/ppo_jump öğrenilmiş, reactive/reactive_jump elle yazılmış referans, RL değil. Kiro adımında kaynaklar ayrı yazılı: Kiro IDE sohbeti (18 Kasım, `kiro_demo_1`, elle yazılmış baseline fikstürü, çizim 2 değil), Kiro iş akışı ajanı (drawing v3-A, Level Doctor değil), drawing_rev_b r3 köprüsünü betikli döngü uzattı (MCP araçlarının çağırdığı aynı WorldStore işlevleri).
- [x] `demo/build_demo.py` (yalnız standart kütüphane): izlenmeyen ya da HEAD'den farklı dosyada ve bulunamayan işaretçide hata veriyor; dosyaları git'e kopyalamadan çıkış klasörüne koyuyor, `data.json` (kaynak commit, sha256, boyut, GitHub bağlantısı) yazıyor. Görünüm Stüdyonun açık laboratuvar teması (R-28). Banner: "Recorded demo: results from real runs on 2026-11-18 and 2026-11-19, run IDs shown". `demo/test_build_demo.py` 10 test; `demo` kiro_checks'e eklendi, KIRO CHECKS: PASS.
- [x] Taze başsız Chromium doğrulaması (`demo/validate_demo.py`, 19 Kasım 2026, tek koşu): yerel sunucu 127.0.0.1:8790, Pages alt yolu `/kiro_project/`, yeni tarayıcı + yeni bağlam. 99/99 kontrol, 0 sayfa hatası, 0 konsol hatası, 0 başarısız istek, 0 HTTP hatası; 23 görüntü yüklendi, 65 sonucun hepsinde koşu kimliği var, 2 video HTTP 200 ve tam boyutla geldi; bu Chromium H.264 için "probably" dedi ve iki mp4 de 0,5 s oynadı (1280 × 720). Chromium her mp4 isteğini tam 200 yanıttan sonra kesti (`net::ERR_ABORTED`, 2), sonuç dosyasında ayrı yazılı. 7,9 s, Playwright Chromium 151.0.7922.34. Ekran görüntüleri `demo/validation/`.
- [x] İnceleme düzeltmelerinden sonra yeniden doğrulama (19 Kasım 2026 23:04, tek koşu, `8623887`): 108/108 kontrol, 0 sayfa hatası; 9 adım, 23 görüntü, 68 sonuç, 2 video. Koşu kimlikleri artık yalnız dosyanın içinden okunuyor (iş kimliği iş klasörünün adı); kimliği olmayan dosyalar "Source" olarak gösteriliyor; commit tarihleri "recorded on or before" (üst sınır) diye yazılıyor; GitHub bağlantıları kurulum commit'ine sabit. "Fall" adımı artık kayıtlarla aynı: yürüyen testçiler kıyıdan düşüyor (son zemin `terrain_1`), zıplayarak ppo_jump 10 koşunun 6'sında, reactive_jump 5'inde geçiyor (tohum 0, iş `db7f9b5d…`).
- [x] `.github/workflows/pages.yml` ("Deploy recorded demo"): `demo/build_demo.py` ile kur, demo testlerini çalıştır, Pages'e yükle. Aynı kurulum komutu yerelde çıkış 0, YAML ayrıştırılıyor.
- [ ] Açık (sahibin elle yapacağı adım): Pages açılamadı. `gh api -X POST repos/CodeRunner24/kiro_project/pages -f build_type=workflow` → "Your current plan does not support GitHub Pages for this repository. (HTTP 422)"; depo özel (private), görünürlük değiştirilmedi. Yapılacak: depoyu herkese açık yap (teslim zaten açık depo istiyor), Settings → Pages → Source "GitHub Actions", Actions → "Deploy recorded demo" → Run workflow (ya da `gh workflow run pages.yml`), sonra https://coderunner24.github.io/kiro_project/ adresini taze bir tarayıcıda aç ve Devpost formuna yaz. O zamana kadar iş akışı yalnız elle tetikleniyor; Pages açılınca `push` tetikleyicisi eklenecek.
- [ ] Açık: R-23.2, seçilen yolun temiz bir klondan belgelenmiş adımlarla denenmesi, henüz yapılmadı. Demo yalnız kayıtlı koşuları gösterir, yeni çizim yorumlayamaz; girdileri sentetik çizimler ve elle yazılmış fikstürler.
