# Yerel Gemma: çizim ve koordinat deneyi

Bu klasör, üç kontrollü dış mekân diyagramını yerel Ollama modeline gönderir. Gerçek kutular çizim kodundan gelir; modele verilmez. İlk görüntüye göre nehir genişletme ve bütün haritayı kaydırma denemeleri yapılır.

```powershell
python -m pip install pillow requests tqdm matplotlib
ollama serve
python -u experiments/ollama_sketch/run_probe.py
```

Ollama zaten açıksa ikinci satırı çalıştırmayın. Model adı varsayılan olarak `gemma4:12b`; başka model `--model` ile seçilebilir. Model otomatik indirilmez.

Görüntüleri hazırlamak için `--prepare-only`; kayıtlı yanıtları yeniden analiz etmek için `--analyze-only` kullanın. Tam koşuyu tekrar çalıştırmak aynı artifacts yollarını günceller; eski bir koşuyu korumak için klasörü önce kopyalayın.

İlk koşu gereksinimleri: Python, yerel Ollama HTTP servisi (`127.0.0.1:11434`) ve vision capability bildiren kurulu model. Yerel istekler dışında bir model servisine veri gönderilmez. `think=false`, `temperature=0`, `seed=42`, `num_ctx=8192`, `num_predict=1800`, JSON formatı kullanılır; ham istek manifestleri ve yanıtlar kaydedilir.

PNG'ler serbest el çizimi değildir: kesin koordinatları olan sentetik diyagramlardır. Üç girdi aynı temel haritanın varyantıdır. Bu deney yalnızca ilk algılama/koordinat/ilişki denemesidir; Unreal veya RL çalıştırmaz.

`scene_draft.json` yalnız bounding box ve seçilmiş 0.1 m/piksel test ölçeği içerir. Yükseklik bilinmez; kimlikler fixture'daki tek örnekli türden atanır. Bunlar genel kimlik eşleştirme veya üretime hazır sahne verisi değildir.

Çıktılar: `RESULTS.md`, ham JSON/JSONL, prompt ve model bilgisi, kutu bindirme PNG'leri, IoU grafiği ve süreler. İlk çağrı model yükleme süresini içerir.
