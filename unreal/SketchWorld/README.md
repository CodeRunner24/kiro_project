# Sketch World — JSON → Unreal C++ MVP

Bu yeni proje `kiro_project` içinde bağımsızdır. Elle yazılmış veya desteklenen kontrollü çizimlerden çıkarılmış JSON'dan zemin, düz nehir, ev ve köprü üretir.

Sonraki doğrulama artık iki kontrollü PNG'den JSON üretip bu C++ girişine bağlıyor: yerel Gemma ölçü notunu/açıklamaları, kod ise sabit paletten hassas geometriyi çıkarıyor. [Ölçek ve iki çizim akışı](../../experiments/sketch_revision/README.md). Model çağrısı Unreal runtime içinde çalışmaz; ayrı Python adımı JSON üretir. RL henüz bağlı değildir.

## Dünya büyüklüğü

`Content/Scenes/baseline.json` içindeki `world_size_m: [100, 75]`, 100 × 75 metre = 7.500 m² oyun alanını belirtir. Bu bir başlangıç ayarıdır; görsel modelin tahmini değildir. İlk sürüm her eksende 10–1.000 metreyi doğrular; bu üst sınır bir performans garantisi değildir.

Çizimde piksel boyutu ile dünyadaki fiziksel boyut ayrıdır:

```text
world_x_m = pixel_x / image_width_px  * world_width_m
world_y_m = pixel_y / image_height_px * world_height_m
Unreal X/Y/Z (cm) = world X/Y/Z (m) * 100
```

Sol üst `(0,0)` → dünya `(0,0)`. X sağa, Y aşağıya, Z yukarıya. 1024 × 768 çizimin merkezi `(512,384)` → `(50,37.5)` metre. Normalize 0–1000 model koordinatlarında önce her ekseni 1000'e bölüp dünya boyutuyla çarparız. Koordinat doğruluğu ayrıca doğrulanmalıdır.

Görsel oranını korumak için genişliği seçip yüksekliği `world_width * image_height/image_width` ile türetiriz. Örneğin 1024 × 768 çizimde 100 metre genişlik → 75 metre yükseklik. Farklı oran istenirse esnetme veya boşluk bırakma açık bir kullanıcı kararı olmalıdır. JSON'daki `image_mapping` şu anda kaynak bilgisidir; runtime'a verilen nesne geometrisi zaten metre cinsindedir.

**Dünya sınırını büyütmek nesneleri kendiliğinden büyütmez.** Elle yazılmış fixture'da sınır değişirse zemin ve nehir boyutları da sözleşmeye göre güncellenmelidir; dışarı taşan veri reddedilir. Görsel→dünya aktarımında yerleşimler seçilen alana eşlenir; karakter boyu, köprü/yol genişliği gibi fiziksel ölçüler ayrıca metreyle belirlenir. Spawn ve sınır çarpışmaları onaylanan dünyadan hesaplanır.

![Metre cinsinden yerleşim](Validation/world_dimensions.png)

## Yapı

- `SceneDefinition`: JSON doğrulama ve metre cinsinden nesne kayıtları.
- `SketchEntity`: türe göre basit kutu geometrisi; evde ayrı çatı component'i.
- `SketchWorldBuilder`: katalogdan materyal seçimi, ID takibi ve mevcut actor üzerinde revizyon.
- `SketchCharacter`: WASD, fare ve zıplama ile birinci şahıs karakter.
- `Scripts/setup_demo.py`: yalnız editörde gerçek `.uasset` materyaller ve başlangıç haritasını hazırlar. Runtime JSON üretimi C++'tadır.
- `SketchWorldTests`: aynı girdinin tekrarı, nesne kimliği, ilgisiz elle düzenleme, katalog doğrulama, ölçek ve gerçek çarpışma sorguları.

Materyal kataloğu C++ tarafından tanımlanır. `mud` gibi anahtarlar `/Game/SketchWorld/Materials` altındaki gerçek assetlere eşlenir. Model dosya yolu gönderemez. Bu MVP materyalleri düz renklidir; gerçek çamur/ahşap texture seti değildir.

## Çalıştırma (PowerShell, repo kökünde)

Doğrulanan kurulum: Unreal 5.8.4; hedef dosyaları 5.8/V7 ayarındadır. Farklı motor için `-EngineRoot` belirtin; uyumluluğu ayrıca derleyin.

```powershell
.\unreal\SketchWorld\Scripts\mvp.ps1 Build
.\unreal\SketchWorld\Scripts\mvp.ps1 Setup
.\unreal\SketchWorld\Scripts\mvp.ps1 Test
.\unreal\SketchWorld\Scripts\mvp.ps1 Play
```

Ölçü notlu iki çizimin ilk/ikinci JSON'unu motor içinde uygulayıp görüntü almak için `mvp.ps1 Drawings` çalıştırın. Bu, nehir genişlemesinde zemin bağımlılığını günceller; önceki `Capture` ise elle hazırlanmış 100 × 75 m köprü uzunluğu örneğini ve betik yürüyüşünü kullanır. Dosyalar `Content/Scenes/` içinde ayrı tutulur.

Kontroller: **WASD** yürü, **fare** bak, **Space** zıpla, **R** köprü revizyonunu uygula, **B** üretilen dünyayı açıkça sıfırlayıp ilk JSON'u yükle, **Home** başlangıca dön. B sıfırlaması üretilen nesnelerdeki elle değişiklikleri siler; normal R güncellemesiyle aynı işlem değildir.

Editör için `.uproject` dosyasını açın ve Play'e basın. JSON geometriyi oyun başlarken üretir; editörde Play öncesi boş harita görmek beklenir. Builder'ın Details panelinde Apply Baseline/Revision ve Reset düğmeleri de bulunur. Başlangıç haritasını üretilen actorlarla kaydetmeyin; MVP yükleme yolu temiz harita ve runtime üretimidir.

İlk JSON 4 entity oluşturur. İkinci JSON köprüyü 18 → 24 metre uzatır: 1 güncelleme, 3 değişmeyen actor. Aynı actor kimlikleri korunur; ikinci dosyanın aynısını tekrar uygulamak kopya üretmez. Eski revizyon açık reset olmadan reddedilir.

`Content/Scenes` dışındaki dosyalar veya modelin ham kutuları otomatik yüklenmez. `original_prompt`, `description`, `drawing_color` metadata olarak saklanır; görsel çıkarım bu projeye henüz bağlanmamıştır.

## Sınırlar

Bu bir blockout: düz zemin, tek düz nehir, kutu ev/çatı ve düz köprü. Arazi yüksekliği, poligon nehir, orman/yol üreticisi, su fiziği, NavMesh, RL, genel override birleştirme ve geri alma henüz yoktur. Su altında gizli bir zemin yoktur; nehirde su yüzeyi çarpışmasızdır.

Elle çatı düzenlemesi yalnız ilgisiz nesne revizyonunda korunur. Aynı ev güncellenirse özellik bazlı çatışma çözümü henüz yoktur. Başka oturumda var olan actorları yeniden keşfetme/persist etme henüz yapılmaz; ID takibi bu runtime oturumuna aittir. Transaction/undo sistemi henüz yoktur.

Testlerdeki çizgi sorguları karakter yürüyüşü veya RL başarı kanıtı değildir. Ayrı `Capture` koşusundaki `-SketchWalkProbe`, gerçek CharacterMovement'e +X hareket girdisi vererek köprü üzerinden yürümeyi dener; konum ve zemin temasını `Validation/walk_probe.json` içinde kaydeder. Bu kontrolcü betik tabanlıdır, öğrenilmiş politika değildir. Paketlenmiş bağımsız `.exe` henüz doğrulanmadı; `Play` editör binary'sinin game modudur.

Ölçülü PNG yalnız fixture çizimidir. `baseline_unreal.png` ve `revision_unreal.png` ancak gerçek motor capture koşusu başarılıysa Unreal görüntüsüdür. `mvp.ps1 Capture` iki görüntü kaydeder, köprü revizyonunu uygular, betik hareket denemesini çalıştırır ve çıkar. Yürüyüş raporundaki `success` ayrıca kontrol edilmelidir; yalnız süreç çıkış kodu test başarısı sayılmaz.
