# Metre ölçeği ve iki çizim — doğrulanan sonuç

İki özgün, kodla çizilmiş PNG; ölçü notu el yazısı fontuyla eklendi. Gerçek kâğıt fotoğrafı değildir.
Yerel model: `gemma4:12b` (11.9B, Q4_K_M). İki bağımsız resim çağrısı; promptta beklenen ölçü/koordinat verilmedi.

| Kontrol | Gerçek sonuç |
|---|---|
| Görseldeki ölçü notu | Her iki resimde `WORLD: 50 m x 30 m` doğru okundu |
| Görselden dünya ölçeği | 50 × 30 metre = 1500 m² |
| Kullanıcıdan açık metre seçimi | Aynı yerleşim 100 × 60 metreye eşlendi ve C++ actor ölçülerinde doğrulandı |
| Ölçek çelişkisi | Açık kaynak seçimi olmadan reddediliyor; eksik ölçü tahmin edilmiyor |
| Değişen kaynak nesne | `river_1`: genişlik 6 → 14 metre |
| Bağımlı güncelleme | Nehir ve zemin: 2 güncelleme, 0 yeni actor |
| Korunanlar | Aynı ev ve köprü actorları; elle değiştirilmiş çatı materyali |
| İkinci çizimi tekrar uygulama | 4 nesne değişmeden kalıyor, kopya yok |
| Fiziksel geometri | Önce kara olan nokta ikinci resimde çarpışmasız nehir; köprü girişinde gerçek boşluk |
| Testler | 4 Python testi + 3 Unreal testi geçti; 1 beklenen negatif-girdi uyarısı |

## Ölçeğin oyuna karşılığı

Harita çerçevesi 1000 × 600 piksel. 50 × 30 metrede 1 piksel = 0.05 metre; harita merkezi `(500,300)` → `(25,15)` metre → Unreal `(2500,1500)` santimetre. Başlık/kenar boşlukları dünya alanına eklenmez.
Boyutlar ayrı iki kaynaktan gelir: kullanıcı sayıları veya görselde okunan ölçü notu. Seçilen kaynak JSON içinde kayıtlıdır. Nesne XY yerleşimi bu ölçeğe eşlenir; yükseklik ve karakter fiziksel ölçüleri ayrı uygulama parametreleridir.

## Model ve kodun sorumluluğu

Gemma ölçü notunu, nesne açıklamalarını ve renk/malzeme önerilerini döndürdü. Hassas kutular, ilan edilen renk paletinden kodla çıkarıldı; beklenen sınır JSON dosyaları geometri hesabına verilmedi. Materyaller uygulamanın kataloğundan seçildi. Modelin kutuları ve materyal önerileri ham yanıtta ayrıca saklandı.
Model ikinci resimde de `bridge_spans_river=true` dedi. Kod, 14 m nehir üzerinde 9 m köprü için her uçta 2.5 m boşluk hesapladı. Unreal çarpışma sorgusu gerçek boşluğu doğruladı. Bu sonuç RL denemesi veya genel geçilmezlik kanıtı değildir.

![İki çizim ve gerçek motor sonucu](artifacts/two_drawings_to_unreal.png)

## Sınırlar ve kayıtlar

Kontrollü renk sözlüğü, tek düz nehir/ev/köprü ve tek zemin. Kimlik ataması bu tek örnekli sözlüğe bağlıdır; genel çoklu nesne eşleştirme tamamlanmadı. Kâğıt fotoğrafı, keyfi el çizimi ve perspektif ölçülmedi. Görsel kalite ve RL bu aşamada geliştirilmedi.
Ham yanıtlar/prompt/ayarlar: `artifacts/drawing_*.prediction.json`, `*.stream.jsonl`, `*.request.json`. Ölçek ve fark: `artifacts/paper_scale/`, `artifacts/user_scale/`. Derlenmiş uygulamaya verilen JSON: `unreal/SketchWorld/Content/Scenes/drawing_*.json`.
Yerel terminal ve motor `.log` dosyaları korunur; Git paylaşımı kaynak, girdi/çıktı PNG/JSON ve özet kanıtlarını içerir. Test ve canlı yükleme aynı şey değildir; ikisi ayrı doğrulandı.
