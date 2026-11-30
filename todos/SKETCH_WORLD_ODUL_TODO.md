# Sketch World durum ve ödül yol haritası

23 Kasım 2026 · Kiroween 2026 Frankenstein ve genel ürün

## Hangi aşamadayız?

**Çalışan ve ölçülmüş bir yerel sürüm adayımız var.** Stüdyoda çizimden Unreal dünyası kurabiliyor, nesneleri düzenleyebiliyor, ikinci çizimde değişiklikleri önizleyebiliyor ve aynı rotayı tekrar test edebiliyoruz. Şimdi ihtiyaç, bu akışın jürinin erişebileceği bir sürüme dönüşmesi ve bir tasarımcının ilk kullanımında işlemesi. Son sürüm `runtime/sw-next` çalışma ağacında, `studio-world-release-20261123` dalında. `2d3b16f` tabanındaki son uygulama değişiklikleri henüz commit edilmedi. Studio 23 Kasım kontrolünde HTTP 200 verdi. [Sürüm ölçümleri](../runtime/release-evidence/SONUC.html)

| Tamamlanan | Kanıt ve kapsam |
| --- | --- |
| Kırmızı rota bağımsız çıkarılıyor | İlk beş ImageGen girdisinde 5/5 rota. Kesik kırmızı rota örneğinde Studio uyardı, çizgi tamamlanınca Unreal testi çalıştı. |
| Açık alanlar ve köprüler kuruluyor | Aynı beş girdide önceki sürümün 3/5 sahnesi 5/5 oldu. Düz ve kıvrımlı geçiş otomatik. Pazarda su seçimi, kısa köprüde hizalama, gece kampında köprü ekleme veya rota değişikliği kullanıcı kararıyla ilerliyor. |
| Unreal’da fizik testi çalışıyor | İlk beş girdiden altı sahne seçeneğinde öğrenilmiş PPO ve elle yazılmış referans ayrı ayrı 10/10 tamamladı. Dört önce/sonra çiftinde 80 başlangıç konumu ve politika dosyası eşleşti. Bu ölçüm, kayıtlı sahnelere ve seed 0 başlangıçlarına ait. |
| Dünya yeniden çizilebiliyor ve geri alınabiliyor | Pazar r4’te tezgâh ve yol değişti. Stüdyoda elle taşınmış, döndürülmüş ve ölçeklenmiş ev korundu. r5’te geri alma doğrulandı. Unreal editöründe r4 için 12/12 aktör etiketi eşleşti. |
| Farklı dünya ve sunum parçaları var | Nehirsiz pazar, gece kampı ve nehirli keşif. Yeni 12 CC0 mesh, temalar, kayıtlı hayalet tekrarları ve bir yarış smoke testi var. 47,75 saniyelik 1440p60 kâğıt laboratuvarı kurgusu mevcut ve sentetik fotoğrafla çekilmiş. |
| Otomasyon ve Kiro altyapısı var | 186 Python testi geçti. Unreal’da 15 temiz, 1 uyarılı başarı, 0 başarısızlık. Kiro spec, steering, hook ve MCP geliştirme kayıtları var. Son sürümde tam Level Doctor önizleme → insan onayı → retest kaydı ayrı bir teslim kalemi. |

[Karşılaştırma ve görseller](../runtime/release-evidence/SONUC.html) · [Pazar tarayıcı testi](../runtime/release-evidence/studio-market/result.json) · [Unreal eşitleme kaydı](../runtime/release-evidence/terminal-editor-sync-release.log) · [Python test terminali](../runtime/release-evidence/terminal-python-release.log) · [Unreal otomasyon indeksi](../runtime/release-evidence/automation-release/index.json) · [Video ve kaynak zinciri](../experiments/demo_clips/PAPER_LAB_CUT.md)

### Oyuncunun gördüğü dünya

| Köy pazarı | Gece kampı | Nehirli keşif |
| --- | --- | --- |
| ![Unreal oyuncu yüksekliğinden pazar](../runtime/release-evidence/renders/market-player/revision_unreal.png) | ![Unreal oyuncu yüksekliğinden kamp](../runtime/release-evidence/renders/camp-player/revision_unreal.png) | ![Unreal oyuncu yüksekliğinden keşif](../runtime/release-evidence/renders/explore-player/revision_unreal.png) |

Pazarın tezgâhları ve kuyusu seçiliyor, fakat araları boş ve zemin tekdüze. Kampta güçlü bir ışık odağı var, fakat çadırın çevresi ve yürünecek alan karanlıkta kayboluyor. Keşifte köprü okunuyor, fakat kıyı basamakları ve düz ufuk hâlâ prototip hissi veriyor. Oyuncu kamerasında bu üç sorun, katalogda eksik olan yeni bir prop türünden daha görünür.

## Frankenstein ve genel ödül için odak

**Bir level designer çizdiği dünyayı Unreal’da kurar, değiştirir ve aynı fizik testini yeniden çalıştırarak o değişikliğin sonucunu görür.** Kırmızı mürekkebin kesin geometrisi, SAM ve Gemma’nın görsel yorumları, sürümlü sahne, Unreal fiziği ve PPO denemesi kullanıcıya aynı kararda yardımcı olur. Kiro Level Doctor vakayı MCP üzerinden inceler, değişikliği önizletir ve insan onayıyla tekrar ölçer. Frankenstein için bu işbirliğini aynı dünya üzerinde görünür kılmak kategorinin tarifine doğrudan cevap veriyor. Araştırmada Sketch2Scene zaten çizimden oynanabilir sahne kuruyor. Sketch World’ün sunum iddiası, çizim değişse bile tasarım kararlarını saklayan ve sonucu tekrar ölçen çalışma döngüsü. [Kiroween kategorileri ve jüri ölçütleri](https://kiroween.devpost.com/rules) · [Sketch2Scene makalesi, yöntem ve sınırlamalar](https://arxiv.org/html/2408.04567v2)

| Jüri ölçütü | Puanı en çok artırmasını beklediğim kanıt |
| --- | --- |
| Etki | Bir indie level designer veya game jam katılımcısı kendi girdiği haritayı kurar, bir öğeyi değiştirir ve test sonucunu okur. Süreyi, yardım ihtiyacını ve nerede takıldığını kaydederiz. |
| Teknik uygulama | Kiro IDE’de yeni MCP araç listesi ve gerçek Level Doctor oturumu. Projeden bir spec, bir hook çıktısı ve aynı vaka için önce/sonra job kimlikleri. |
| Tasarım | İki okunaklı dünya, çizim ile Unreal arasında kolay takip, tek bir ana eylem ve hatayla karşılaşınca harita üzerinde açık düzeltme. |
| Yenilik | İkinci çizimde rota ve bir nesne değişirken elle yerleştirilen öğe kalır. Kontrollü fizik denemesi, onay ve geri alma aynı revizyon zincirinde görünür. |
| Sunum | Tek bir çizimle başlayıp oynanan Unreal dünyasında biten İngilizce demo. İlk 15 saniyede çizim ve karşılığı, çekimin sonunda önce/sonra ve erişilebilir deneme bağlantısı. |

Ölçütlerin her biri %20. Frankenstein ve genel sıralama için en iyi ortak yatırım, uçtan uca çalışan ve kolay denenebilen aynı hikâye. En İyi Demo ödülü ayrıca sunum puanı ve genel sıralamada ilk %10 koşuluna bağlı. [Devpost değerlendirme ve ödül kuralları](https://kiroween.devpost.com/rules)

## P0 · Teslimi mümkün kılan işler

Yerel Studio erişimi doğrulandı. GitHub bağlayıcısı depo için 404 döndürdü ve beklenen Pages adresi doğrulanamadı. Jürinin dışarıdan erişimi açık teslim kalemi.

- [ ] **Son sürümü paketle ve dışarıdan aç.** `runtime/sw-next` içindeki uygulama, gerekli lisanslı assetler ve yayımlanacak küçük kanıt dosyaları için hedef diff çıkar. Satır sonu gürültüsünü ayıkla, seçili değişiklikleri release commit’ine al. Windows'ta temiz kurulumdan aynı örneği aç, değiştir ve test et. Çalışan erişim için bir Windows test build’i veya kullanılabilir bir Studio dağıtımı dene. Kayıtlı Pages demosu tanıtım ve kanıt katmanı olarak da kullanılabilir. **Bitti ölçütü:** test eden kişi bağlantıya gizli pencereden ulaşabiliyor ve belirtilen işlevi yapabiliyor. Repo görünürlüğü, dağıtım ve Devpost teslimi yayın onayıyla ilerler. [Mevcut teslim listesi](../docs/USER_TODO.md) · [Devpost erişim şartları](https://kiroween.devpost.com/rules)
- [ ] **İki çekimlik demo senaryosunu sabitle.** Ana vaka nehirsiz pazar. Çizim → Unreal’da oynama → evi taşıma → ikinci çizimde tezgâh ve yol değişirken evin kalması. Ardından kısa gece kampı vakasında anlamlı bir sorun → Kiro önizlemesi → insan onayı → aynı fizik testi. Tek bir sahneyle tam döngü tutarlı çalışırsa çekimi onunla sadeleştir. **Bitti ölçütü:** kayıttaki çizim, revizyon ve Unreal koşusu kimliklerle birbirine bağlı, sonuç videosu 2:15–2:45 ve üç dakikanın altında. [Doğrulanmış video taslağı](../experiments/demo_clips/PAPER_LAB_CUT.md)
- [ ] **Gerçek Kiro Level Doctor oturumunu kaydet.** Aktif Kiro IDE’de yeni MCP araçlarını doğrula. İlk test, değişiklik önizlemesi, kullanıcının açık onayı ve aynı seed ile yeniden test ekranda olsun. Önce mevcut güvenilir Drawing 2-B ile prova et. Kamp aynı akışta doğrulanırsa finalde onu kullan. Studio içi onarım ve önceki Codex MCP koşusu kendi adlarıyla kalır. **Bitti ölçütü:** iki job ID, uygulanan patch ve iki kontrolcünün sonucu tek kayıtta. [Oturum adımları](../docs/LEVEL_DOCTOR_SESSION.md)
- [ ] **Yeni girdi ve ilk kullanım provası.** Daha önce kullanılmamış iki ImageGen haritası hazırla. Biri nehirsiz, biri rota veya yüzey belirsizliği içersin. Bağımsız bir denemede ilk oynanabilir sahneye süreyi, kullanıcıya gösterilen soruları ve yanlış yerleşimleri yaz. Gönüllü bir tasarımcının telefon fotoğrafı bulunursa ayrı bir örnek olarak ölç. **Bitti ölçütü:** en az bir yeni girdi yükleme → kullanılabilir sahne → düzenleme → yeniden test döngüsünü tamamlıyor. ImageGen girdileri etiketli. [Mevcut çizim seti](../runtime/release-evidence/SONUC.html)
- [ ] **Teslim kanıtını güncelle.** İngilizce README ve Devpost açıklamasına son sürüm, `LICENSE`, kökte `.kiro`, kurulum/test talimatı, çalışan deneme linki, herkese açık YouTube videosu ve Kiro kullanım özeti. README’de hâlâ önceki notlar bulunduğu için güncel bulguların kaynağı sürüm raporu. **Bitti ölçütü:** jüri sayfasından video, çalışan deneme ve repo gizli pencerede açılıyor. [Devpost taslağı](../docs/DEVPOST.md) · [Kiro çalışma kanıtı](../docs/KIRO.md) · [Teslim kuralları](https://kiroween.devpost.com/rules)

## P1 · Ödül için en değerli ürün iyileştirmeleri

- [ ] **İlk yeni özellik olarak çakışmayı haritada düzelt.** Köprüden bağımsız tek vaka seç. Örneğin ikinci çizimde çarpışmalı bir kaya rotayı kapatsın. Unreal temas veya takılma konumunu raporlasın, Studio çizimde bölgeyi işaretlesin, Kiro mevcut sürümlü patch ile kayayı taşıma veya rotayı yeniden çizme önerisini önizletsin. Kullanıcı uygulasın veya geri alsın. **Bitti ölçütü:** aynı başlangıçlarda tekrar üretilebilen önce/sonra ve önizleme açıkken ilk sürümün değişmediğinin kontrolü. Çekim tarihi yaklaşırsa mevcut kamp onarımı hazır alternatif.
- [ ] **İki dünyayı oyuncu yüksekliğinden cilala.** Pazarda toprak meydan, tentelerin altında kasa ve sepet kümeleri, arka planda birlikte okunabilen iki ev silueti. Kampta çadır girişine yumuşak ışık, fenerlerle yön işareti ve katmanlı ağaç hattı. Geçişin yüzey malzemesi, kıyı kenarı ve yolun görsel sürekliliğini düzelt. Gün/gece karelerini aynı kamera ve sahneyle karşılaştır. **Bitti ölçütü:** iki görüntüde başlangıç, yürünecek yön ve odak bir bakışta seçiliyor. Dekor değişiminde aynı sahne, seed ve politika ile sonuç korunuyor. [Mevcut asset ve lisans kaydı](../docs/ASSETS.md)
- [ ] **Çizim yorumunu görünür ve düzeltilebilir yap.** Örneğin bir kuyu ev sanılırsa aynı bölgede tür değiştir. Kesik rotayı kullanıcı çizim üstünde tamamlayabilsin. Fast CV sonucunu önce önizlet, SAM ve Gemma sürecinde anlamlı ilerleme göster. İlk beş çizimde hibrit işlem 115–160 saniye sürdü, medyan 127 saniye. **Bitti ölçütü:** aynı girdi üzerinde tıklamayla düzeltme, ardından yeniden yükleme olmadan sahne kurma ve sonraki revizyonda seçimi koruma. [Sürüm ölçümleri](../runtime/release-evidence/SONUC.html)

## P2 · Yarışma sonrası genel ürün

- [ ] **Simgeden etkileşime geç.** İlk üç anlaşılır simgeyi başlangıç, kontrol noktası ve toplanabilir nesne olarak seç. Studio’da düzenlenebilir olsun ve Unreal’da tetiklensin. Böylece çizilen harita içinde tasarlanabilir bir oyun hedefi olur.
- [ ] **Asset kataloğunu tematik ve tekrar kullanılabilir yap.** Pazar, kamp ve kıyı kitleri aynı ölçek ve renk diline sahip olsun. Katalogda aday simge, önizleme, lisans ve çarpışma profili bulunsun. Önce mevcut modellerin kombinasyonları, sonra ihtiyaç görülen yeni parçalar.
- [ ] **Unreal düzenlemelerini kalıcılaştır.** Editörde konum, yön ve ölçek değişikliklerini sürümlü dünyaya geri alma, çakışma önizlemesi ve kaydedilebilir level/export. README’de editörden geri dönüş şu anda katalog gövde malzemesiyle sınırlı, üretilen aktörler geçici. [Editör sınırları](../README.md#known-limits)
- [ ] **Genelleme ve performansı ölç.** Yeni haritaları ve telefon fotoğraflarını ayrı değerlendirme seti yap. Nesne türü ve konumu, rota başarısı, birinci sahneye süre ve kullanıcı düzeltme sayısını kaydet. Fizikte farklı seed ve başlangıç varyasyonları, PPO ile elle yazılmış referans aynı koşullarda. Rota bilmeden hedef bulma ve çoklu su geometrisi ayrı geliştirme deneyleri. [Önceki kontrolcü deneyleri](../experiments/rl_worlds/README.md)

## Takvim ve karar

| Tarih | Teslim hedefi |
| --- | --- |
| 23–25 Kasım | Sürüm adayının seçili diff’i, temiz kurulum, dışarıdan çalıştırma seçeneği ve Kiro provası |
| 26–29 Kasım | Pazar ve kampın cila turu, bir yeni girdi, gerçek Kiro kaydı ve video çekimleri |
| 30 Kasım–2 Aralık | İngilizce kurgu, anonim erişim kontrolü, Devpost taslağı ve bütün bağlantılar |
| 3 Aralık | Hedef teslim ve hata payı. Resmî kapanış 5 Aralık 01.00 Türkiye saati. |

**Plan incelemesi:** Birinci taslakta asset sayısı ve yeni geçişler baştaydı. Oyuncu kareleri ve yarışma kıstasları, erişim ve kurgu işlerinin önce gelmesi gerektiğini gösterdi. İkinci taslakta canlı Kiro ve yeni fizik vakası aynı çekime bağlıydı. Bağlantı veya yeni vaka gecikirse finali tutmaması için kanıtlanmış onarım provası ve sabit bir video senaryosu eklendi. **Bu sırayla plan uygulanabilir.** Yayıma hazır saymak için çalışan dış erişim ve gerçek Kiro kaydı gerekiyor. Hedef tarihler ve önerilen çıkarımlar bu incelemenin seçimleri. Üniversite öğrencisi bonusu tüm ekip üyeleri şartları karşılıyorsa değerlendirilebilir. İstenirse zaman içinde yayımlanan, yarışmayı açıkça anan Kiro yazısı blog bonusu için de kullanılabilir. [Resmî koşullar ve kapanış](https://kiroween.devpost.com/rules)

**İlk iş:** Sürüm adayının dosya listesini çıkarıp temiz Windows kurulumunda pazarın çizim → Unreal → ikinci çizim akışını çalıştırmak. Bu prova hem gönderilebilir paketin kapsamını hem de videonun ana çekimini sabitler.
