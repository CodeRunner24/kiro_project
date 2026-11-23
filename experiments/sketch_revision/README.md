# Metre ölçeği ve iki çizimden sahne revizyonu

Bu deney iki kodla çizilmiş PNG üretir. El yazısı fontuyla `WORLD: 50 m x 30 m` notu eklenir. Bunlar insanın çizdiği kâğıt fotoğrafları değildir; fotoğraf/perspektif ve serbest el çizimi genellemesi henüz ölçülmez.

Yerel `gemma4:12b` iki resmi ayrı ayrı okuyarak ölçü notu, nesne türleri, renk, malzeme önerisi, açıklama ve yaklaşık kutular döndürür. Promptta beklenen koordinat veya ölçü cevabı verilmez. Modelin ham yanıtı, prompt, ayarlar ve görüntü hash'i kaydedilir. `original_prompt` kullanıcı metnidir; kullanıcı metin girmediyse boş kalır. Modele gönderilen talimat ayrı request kaydındadır.

## Ölçek seçimi

- `auto`: Kullanıcı sayı girdiyse onu kullanır; okunabilir bir ölçü notu da varsa çelişkiyi reddeder. Sayı girilmediyse okunabilir ölçü notunu kullanır. Hiçbiri yoksa boyut tahmin etmez.
- `paper`: Görsel modelin okuduğu ölçü notunu açıkça seçer. Kullanımda notun kullanıcıya gösterilip onaylanması gerekir; iki örnekte doğrulanması genel OCR garantisi değildir.
- `user`: Kullanıcının girdiği genişlik/yüksekliği açıkça seçer; farklı kâğıt ölçüsünü bu tercihle geçersiz kılar. Seçim kaynak kaydına işlenir.

```powershell
# İki resmi yerel modele gönder, resimdeki ölçü notunu kullan:
python -u experiments/sketch_revision/pipeline.py

# Aynı resimler ve kayıtlı model yanıtlarında kullanıcının yazdığı metre değerlerini kullan:
python -u experiments/sketch_revision/pipeline.py --reuse-predictions --scale-source user --width-m 100 --height-m 60

# Metre seçimi, çelişki, eksik ölçü ve görüntü geometrisi kontrolleri:
python -m unittest discover -s experiments/sketch_revision -p test_pipeline.py -v
```

Mevcut CLI bu kontrollü test girdilerini üretir; genel resim yükleme arayüzü henüz yoktur. Gereksinimler: Python, Pillow, NumPy, Requests, tqdm, Matplotlib ve kurulu yerel görsel Ollama modeli. Yeni ağırlık indirmez veya eğitim başlatmaz. Tam koşu kendi artifacts dosyalarını günceller; eski koşuyu korumak için önce klasörü kopyalayın.

Çizimdeki harita çerçevesi 1000 × 600 pikseldir; başlık/kenar boşluğu dünyaya katılmaz. Harita boyutu PNG'deki desteklenen renklerden bulunur. 50 × 30 metre seçilirse X/Y ölçeği `0.05 m/pixel`; merkez `(500,300)` harita pikseli → `(25,15)` metre → Unreal'da `(2500,1500)` santimetre olur. 100 × 60 metre açık kullanıcı seçimi aynı XY yerleşimini iki kat büyütür. Karakter boyu, ev yüksekliği ve tabliye kalınlığı modelden çıkarılmaz; uygulamanın fiziksel varsayılanlarıdır.

## Geometri ve revizyon

Geometri, ilan edilmiş sabit renk paletinin piksellerinden çıkarılır; Gemma'nın hatalı kutuları doğrudan üretime gönderilmez. Kod, beklenen sınır JSON dosyalarını okumaz. Materyal seçimi uygulamanın renk→materyal kataloğundan gelir; modelin önerisi ayrı ham kayıttadır. Bu yol tek düz nehir, tek ev, tek köprü ve tek zemin içeren kontrollü çizim dilini destekler. Aynı renkte birden fazla ayrı nesne, poligon/spline, taranmış/gölgeli fotoğraf henüz desteklenmez.

İlk ve ikinci resmin geometri kayıtları karşılaştırılır. İkinci resimde nehir 6 → 14 metre genişler; ev ve köprü değişmez. Zemin nehri çevrelediği için nehir revizyonu zemin geometrisini de etkiler. Köprünün kendisi değişmese de geçiş testi yeniden yapılmalıdır. Kimlikler bu tek örnekli kontrollü sözlükte türden atanır; genel nesne eşleştirme algoritması tamamlanmış sayılmaz.

Çıktılar `artifacts/paper_scale/` ve `artifacts/user_scale/` altındadır. Unreal'a aktarılacak dosyalar otomatik olarak `Content/Scenes/drawing_a.json`, `drawing_b.json` ve `drawing_user_a.json`, `drawing_user_b.json` şeklinde yazılır.

Unreal proje klasöründe `Scripts/mvp.ps1 Build` ve `Test` çalıştırılır. Test, resim A/B revizyonunda aynı actorların korunduğunu, zemin çarpışmasının gerçekten değiştiğini ve açık kullanıcı boyutunun gerçek Unreal ölçülerine taşındığını doğrular.

Canlı görüntüleme için:

```powershell
& 'D:\epic\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe' '.\unreal\SketchWorld\SketchWorld.uproject' /Game/SketchWorld/Maps/Demo -game -windowed -SketchBaseline=drawing_a.json -SketchRevision=drawing_b.json
```

`R` ikinci çizimin JSON'unu uygular; `B` açık sıfırlama ile ilkine döner. Bunlar runtime C++ işlemleridir. RL, görsel kalite iyileştirmesi ve yeni asset üretimi bu deneyin kapsamında değildir.

## Kanıtlar

`artifacts/unreal/` gerçek motor PNG'lerini; `RESULTS.md` test sonuçlarını ve kapsamı içerir. `.log` dosyaları yerelde tutulur, Git'e eklenmez. Model JSON/JSONL yanıtları, istek manifestleri, geometri ve fark kayıtları depoda paylaşılır.
