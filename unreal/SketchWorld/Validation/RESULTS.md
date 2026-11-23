# İlk C++ MVP doğrulaması

Motor: yerel kurulumdan doğrulanmış Unreal 5.8.4. Windows Editor Development derlemesi başarılı.
Alan: elle seçilmiş 100 × 75 metre; dört elle tanımlanmış entity. Model çıkarımı veya RL bu koşuya bağlı değil.

## Otomatik testler

| Test | Durum | Uyarı | Hata |
|---|---|---:|---:|
| SketchWorld.MVP.BoundsScaleAndValidation | Success | 0 | 0 |
| SketchWorld.MVP.ImportRevisionAndPreservation | Success | 1 | 0 |
| SketchWorld.MVP.TwoDrawingsAndMeters | Success | 0 | 0 |

Uyarı, kasıtlı geçersiz materyal girdisinin reddedilmesiyle üretilen beklenen uygulama kaydıdır. Testlerin güncel durumları yukarıdaki tabloda yer alır.

TwoDrawingsAndMeters, 50 × 30 metre ölçü notlu iki çizimden gelen sahneleri ayrıca doğrular. BoundsScaleAndValidation, kullanıcının açıkça seçtiği 100 × 60 metre ölçeğinin gerçek actor boyutlarına aktarılmasını da denetler.

Kontrol edilenler: ilk import, köprünün aynı actor üzerinde uzaması, ilgisiz actorların kimliği, ev çatısındaki elle materyal değişikliği, ayrı manuel dekor, tekrar importta nesne sayısı, eski revizyon reddi, geçersiz materyal/dosya yolu reddi, ölçek ve alan sınırı, kara/köprü çarpışması ve nehirde fiziksel boşluk.

## Gerçek runtime kaydı

```text
Scene r1 | 100x75 m | created 4 updated 0 unchanged 0 removed 0
Scene r2 | 100x75 m | created 0 updated 1 unchanged 3 removed 0
```

İki PNG gerçek Unreal render çıktısıdır. Karşılaştırma grafiği bunları yan yana sunar; kaynak PNG dosyaları korunur.

![Gerçek motor görüntüleri](revision_comparison.png)

## Fiziksel yürüyüş denemesi

Sonuç: `True`; köprü zeminine temas: `True`; havada kalma/düşme: `False`.
Başlangıç X=22 m; son konum X=70.062 m, Y=37.50 m. Kayıtlı süre 11.732 saniye; ilk 2 saniye hazırlık içerir.
Girdi: sabit +X AddMovementInput; motorun gerçek CharacterMovement, kapsül ve çarpışması kullanıldı. NavMesh veya öğrenilmiş politika kullanılmadı. Köprü revizyonu aynı runtime koşusunda uygulanır; hareket sırasında köprü uzunluğu dışında geometri değişmez.

![Yürüyüş konum kaydı](walk_trace.png)

## Kapsam ve tekrar

Bu, tek sahnenin ilk C++ import/güncelleme ve fiziksel geçiş doğrulamasıdır. Genel dünya üretimi, gerçek çizim doğruluğu, RL öğrenme/genelleme, genel override çatışma çözümü veya paketlenmiş build başarısı göstermez.
Tekrar: `Scripts/mvp.ps1 Build`, `Setup`, `Test`, `Capture`. Ham kayıtlar: `build.log`, `setup.log`, `tests.log`, `capture.log`, `Automation/index.json`, `walk_probe.json`.
Ölçülü `world_dimensions.png` JSON diyagramıdır; gerçek motor PNG dosyaları `baseline_unreal.png` ve `revision_unreal.png` isimlerindedir.
