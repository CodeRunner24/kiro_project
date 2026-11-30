# Kiro Level Doctor kaydı · adım adım

Jüri videoda Kiro'yu görmek istiyor: spec, hook, steering ve gerçek bir ajan oturumu. Spec, hook ve steering dosyaları filmde ve sitede zaten var. Eksik olan tek şey, Kiro IDE'de Level Doctor'ın çalıştığı ve senin onay verdiğin gerçek bir ekran kaydı.

## Hazırlık (5 dk)

1. **Kiro kredisini kontrol et.** 21 Kasım'da 4000 kredinin 3725'i kullanılmıştı. Bu oturum birkaç kredi harcar.
2. **Ollama açıksa kapat.** Unreal ile GPU belleğini paylaşmasın.
3. Proje kökünde PowerShell'i aç ve kayıt için temiz bir dünya hazırla:
   ```powershell
   python experiments/kiro_level_doctor/prepare_obstacle_world.py --world award_kiro_take_3
   ```
   Komut var olan bir dünyanın üstüne yazmaz. Bu ad doluysa `award_kiro_take_4` gibi yeni bir ad ver.
4. Kiro IDE'de bu klasörü aç (`kiro .`). Sol alttaki MCP panelinde `sketch-world` yeşil olmalı ve 16 araç görünmeli. `unreal-mcp` yalnızca Unreal Editor açıkken yeşil yanar. Bu kayıt için ona gerek yok.
5. Ekran kaydını başlat. Windows'ta `Win + Alt + R` yeterli. OBS de kullanılabilir.

## Kayıt (3–5 dk, filme dört kısa kesit girer)

1. Sohbet panelinde ajan olarak **level-doctor**'ı seç.
2. Şunu **yapıştır**. Canlı yazma, jüri kuralı gereği istenmiyor:
   > Inspect `award_kiro_take_3`. Run both_jump on the saved route, 10 starts each at seed 0, and show me what physically stalled the character. Use `preview_route_obstacle_repairs` with the completed job ID. Stop at the patch preview so I can review it.
3. Ajan `run_playtest` çalıştırır. Beklenen sonuç 0/10 ve 0/10. Önizlemede taşınacak kaya ya da değişecek rota görünür.
4. Önizleme ekrandayken **onay ver**:
   > Yes, apply it and test again with the same seed.
5. Yeniden test sonucu ekranda kalsın. Beklenen 10/10 ve 10/10. İki job ID de görünür olmalı.
6. Kaydı durdur.

## Sonra

1. Videoyu `runtime/award-evidence/kiro-recording/level-doctor.mp4` olarak kaydet.
2. Kayıtta dört anın saniyesini not et: prompt'u yapıştırdığın an, önizlemenin göründüğü an, onayı verdiğin an ve yeniden test sonucunun göründüğü an. Filmi bu anlarla yeniden kur. Her an filme 2,8 saniyelik bir kesit olarak girer:
   ```powershell
   apps/studio/.venv/Scripts/python.exe -u experiments/frankenstein_film/cut_film_v2.py --kiro-recording runtime/award-evidence/kiro-recording/level-doctor.mp4 --kiro-marks 4,95,110,190
   ```
   `--kiro-marks` verilmezse kaydın tamamı 10 saniyeye hızlandırılır. Bu durumda yazılar okunmaz.
3. İki job ID'yi `docs/KIRO.md` dosyasındaki "Level Doctor" bölümüne yaz.

## Takılırsan

| Belirti | Çözüm |
|---|---|
| `sketch-world` kırmızı | Kiro'yu proje klasöründe aç. `python` PATH'te olmalı ve `pip install mcp` gerekli. |
| `run_playtest` uzun sürüyor | İlk açılışta Unreal 60 saniye kadar başlıyor. Normal. |
| Gemma hatası (`500`) | Bu oturumda Gemma kullanılmıyor. Studio'da hibrit yorum için Ollama'yı `OLLAMA_FLASH_ATTENTION=0` ile başlat. |
