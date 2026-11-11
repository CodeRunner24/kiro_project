# Sketch World

Kuşbakışı çizimden düzenlenebilir Unreal dünyası üretme, çizim revizyonlarını koruyarak uygulama ve ileride RL karakteriyle test etme projesi.

Mevcut çalışan örnek: yerel görsel modelden ölçü notunu okuma, kullanıcının metre boyutunu seçmesi, kontrollü renkli iki çizimden geometri çıkarma ve Unreal C++ actorlarını ID'lerini koruyarak güncelleme. Görsel kalite ve RL entegrasyonu sonraki aşamalardır.

- [Güncel TODO](todos/sketch_world_todo.md)
- [Metre ölçeği ve iki çizim deneyi](experiments/sketch_revision/README.md)
- [İlk yerel Gemma koordinat deneyi](experiments/ollama_sketch/RESULTS.md)
- [Unreal C++ MVP ve çalıştırma](unreal/SketchWorld/README.md)
- [Ölçek/revizyon sonuçları](experiments/sketch_revision/RESULTS.md)

Kurulumda model ağırlığı indirilmez. Görsel deneyler için yerel Ollama ve `gemma4:12b`, Python ve ilgili README'deki paketler gerekir. Unreal örneği Windows üzerinde Unreal 5.8.4 ve Visual Studio 2022 C++ araçlarıyla doğrulandı. Ham model çıktıları ile desteklenen çizim diline ait deterministik geometri ayrı tutulur.

İlk belgeler `plans_rules_htmls_documents/` altındadır. Buradaki eski oda–kapı önerisi kabul edilen ürün kapsamı değildir; güncel TODO dış mekân dünyası üzerinden ilerler.
