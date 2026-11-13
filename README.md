# Sketch World

Kuşbakışı çizimden düzenlenebilir Unreal dünyası üretme, çizim revizyonlarını koruyarak uygulama ve öğrenilmiş RL karakteriyle test etme projesi.

Mevcut çalışan örnek: yerel görsel modelden ölçü notunu okuma, kullanıcının metre boyutunu seçmesi, kontrollü renkli iki çizimden geometri çıkarma ve Unreal C++ actorlarını ID'lerini koruyarak güncelleme. İlk RL pilotunda kırmızı rota metreye çevrilip PPO politikası gerçek Unreal CharacterMovement üzerinde eğitildi. Genel çizim desteği, kullanıcı arayüzü ve görsel kalite geliştirmeleri sürüyor.

- [Güncel TODO](todos/sketch_world_todo.md)
- [Rota çizim arayüzü: kurulum ve kullanım](apps/route_lab/README.md) — `./apps/route_lab/start.ps1`
- [Fotoğraftaki kırmızı rota: koordinat ölçümleri ve Gemma karşılaştırması](experiments/photo_path/RESULTS.html)
- [Metre ölçeği ve iki çizim deneyi](experiments/sketch_revision/README.md)
- [İlk yerel Gemma koordinat deneyi](experiments/ollama_sketch/RESULTS.md)
- [Imagegen girdileri ve köprü temas kontrolü — HTML rapor](experiments/imagegen_probe/RESULTS.html)
- [Kırmızı rota ve gerçek Unreal RL pilotu — HTML rapor](experiments/rl_path/RESULTS.html)
- [Rota üzerindeki engel: dondurulmuş PPO ve kontrolcü karşılaştırması](experiments/rl_obstacle/RESULTS.html)
- [Yatay sensörlü PPO eğitimi ve görülmemiş engellerde test](experiments/rl_sensor/RESULTS.html)
- [RL pilotunu tekrar çalıştırma](experiments/rl_path/README.md)
- [Unreal C++ MVP ve çalıştırma](unreal/SketchWorld/README.md)
- [Ölçek/revizyon sonuçları](experiments/sketch_revision/RESULTS.md)

Kurulumda model ağırlığı indirilmez. Görsel deneyler için yerel Ollama ve `gemma4:12b`, Python ve ilgili README'deki paketler gerekir. Unreal örneği Windows üzerinde Unreal 5.8.4 ve Visual Studio 2022 C++ araçlarıyla doğrulandı. Ham model çıktıları ile desteklenen çizim diline ait deterministik geometri ayrı tutulur.

İlk belgeler `plans_rules_htmls_documents/` altındadır. Buradaki eski oda–kapı önerisi kabul edilen ürün kapsamı değildir; güncel TODO dış mekân dünyası üzerinden ilerler.
