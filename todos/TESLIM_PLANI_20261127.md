# Sketch World — Kiroween 2026 teslim planı (27 Kasım → son teslim 5 Aralık 01:00 TR)

## Bağlam (okuduklarımın özeti)
- **Ürün:** Kâğıda çizilen kuşbakışı harita → OpenCV + SAM 3.1 + Gemma 4 ile yorum → sürümlü sahne (JSON) → Unreal 5.8 C++ dünyası → PPO/BC+PPO test karakteri rotayı 10 kez koşar → harita yeniden çizilince elle yapılan düzenlemeler korunur → Kiro Level Doctor MCP ile düzeltme önizler, insan onaylar, yeniden test eder. Frankenstein: göz=OpenCV, beyin=SAM+Gemma, kalp=Unreal, bacak=RL, kol=MCP, yüz=Reflex Studio, cıvata=Kiro.
- **Tarihçe:** 4 Kasım ChatGPT planı (`plans_rules_htmls_documents/plan.html`), 11–13 Kasım Codex MVP, 18–22 Kasım Kiro (12 spec, 8 steering, 4 hook, level-doctor agent, workflow’lar), 22–24 Kasım Codex (krediler bitince).
  - `Downloads/chat.pdf`, `chatt.pdf` ve `export.pdf` bu projeyle ilgili değil (burs görüşmesi ve banka sunumu).
- **Kod üç ayrı yerde:**
  1. `main`: `2d3b16f`. Ayrıca commit edilmemiş 26 dosya var.
  2. `runtime/sw-next`: worktree, 41 gerçek değişiklik var, hiçbiri commit edilmemiş.
  3. **`runtime/sw-award`: en güncel kopya.** `award-next` dalında 5 commit var ve bunlar uzak depoya gönderilmedi (remote tanımlı değil). Frankenstein sitesi de commit edilmemiş.
- **Demo:**
  - Canlı site: https://sketch-world-frankenstein.pages.dev/. Ana sayfa koyu yeşil ve sade. Eski “Monster Lab” demosu `/classic/` altında, oraya sadece link ile gidiliyor.
  - Final film: `runtime/sw-award/runtime/award-evidence/frankenstein-film/Sketch-World-Its-Alive.mp4`, 49 sn, 1080p60.
  - Müzik `score.py` ile numpy’da sentezlenmiş. Lisans sorunu yok ama Frankenstein havası da yok.
- **Unreal MCP:** UE 5.8 ile gelen deneysel `ModelContextProtocol` eklentisi, adres `http://127.0.0.1:8001/mcp`. Kiro ve Codex’te tanımlı, Claude Code’da tanımlı değil. Sadece editör açıkken çalışır.

## Bulunan hatalar ve eksikler (önem sırasıyla)
1. **Güvenlik:**
   - Kiro oturum logunda HF token (`hf_bQnro…`) açık metin olarak duruyor.
   - Codex loglarında Cloudflare token (`cfut_jHPa…`) açık metin olarak duruyor.
   - İkisi de iptal edilmeli (rotate).
2. **Teslim şartı karşılanmıyor:**
   - GitHub repo (CodeRunner24/kiro_project) **PRIVATE**.
   - `main` 18 commit ileride ve push edilmemiş.
   - sw-award’ın remote’u yok.
   - YouTube’a yüklenmiş bir video yok.
3. **Hikâyenin kilit anı Kiro değil Codex:** MCP ile köprü düzeltmesini Codex yaptı. Level Doctor ajanı Kiro IDE’de hiç çalıştırılmadı (Codex denemesi `os error 2` hatası verdi). Jüri “Kiro kullanımı” kriterine bakacak.
4. **Video zayıf:**
   - 49 sn kısa. Jüri e-postası 3 dakikanın altını şart koşuyor; hedef 2:00–2:40 olmalı.
   - Kamera neredeyse sabit, üstten bakan geniş planlar.
   - Kontak sayfasında çizimdeki öğeler Unreal’da görünmüyor:
     - Kamp: nehir ve köprü yok.
     - Parkur: evler yok.
     - Pazar: tarla ve kuyu seçilmiyor.
   - Kiro ekranı (spec, hook, steering) videoda hiç görünmüyor. Jüri e-postası bunu özellikle istiyor.
   - Müzik jenerik bir elektronik beat.
5. **Site parçalı:** yeni ana sayfa ile Monster Lab `classic/` ayrı sitelerde duruyor. `frankenstein.py`, kendi klonunun dışındaki dosyalara bağımlı (`ROOT.parent/route-crossing-20261123`). Studio canlı çalışmıyor, yalnızca ekran görüntüsü var.
6. **Belgeler eskimiş:**
   - README, DEVPOST ve DEMO_SCRIPT eski 68 sn’lik videoyu ve çalışmayan github.io linkini gösteriyor.
   - Test sayıları dosyalar arasında çelişiyor (120, 130, 180, 186).
   - `KIRO.md` içinde “R-20…R-27 has no tasks” yazıyor, bu artık doğru değil.
7. **Küçük sorunlar:**
   - MCP portu sw-award’da 8021, diğer kopyalarda 8001.
   - `pipeline.py` içinde Türkçe log mesajları var.
   - `.git` 856 MB ve hiç paketlenmemiş.
   - Bütün çizimler sentetik; gerçek kâğıt fotoğrafı yok.

## Plan

### Aşama 0 — Güvenlik ve tek kaynak (ilk gün)
1. HF ve Cloudflare token’larını kullanıcı iptal eder; benim erişimim yok. Repo içinde son bir secret taraması yaparım (`git log -p` + grep).
2. **Kanonik kod = `runtime/sw-award`.**
   - Önce `git bundle` ile yedek alırım.
   - Uncommitted Frankenstein site dosyalarını commit ederim.
   - main’deki ve sw-next’teki gerçek değişiklikleri satır sonu gürültüsünü ayıklayarak karşılaştırırım; sw-award’da eksik olanları aktarırım.
   - `award-next` dalını main repoya fetch edip `main`’e merge ederim. Böylece kökte tek bir repo kalır.
3. `frankenstein.py` ve `validate_frankenstein.py` içindeki klon dışı yolları repo içine taşırım. MCP portunu tek değere (8001) sabitlerim.

### Aşama 1 — Disk temizliği (onaydan sonra, sırayla)

| Silinecek | Kazanç |
|---|---|
| `experiments/demo_clips/artifacts/{cinematic,lab-cut,featured}/**/frames/` (mp4’ler kalır) | ~22.7 GB |
| `runtime/release-rehearsal-20261122-222242` | ~5 GB |
| main `runtime/`’daki eski karalama klasörleri: `demo_try`, `r20_*`, `feat00*`, `studio_export_*`, `studio_uploads_export`, `demo-video-before-remaster`, `imagegen-e2e…`, `paper_cut_uploads`, `ue_ddc` | |
| `unreal-mcp-codex…/UnrealEditor.log` | |
| `experiments/training_timelapse/frames` | |
| Aşama 0’daki merge’den sonra `runtime/sw-next` (`git worktree remove`) | ~3 GB |
| sw-award içi: `ue_ddc`, `shader_work`, `bun-cache`, `player-win64` (eski), `player-zip-verification` ve eski `*-states/-uploads/-web` provaları (`award-*` ve `final-*` hariç) | |
| `unreal/**/Intermediate,DerivedDataCache` | |

- `git gc` ile `.git` paketlenir.
- **Dokunulmayacaklar:** `Binaries`, final mp4’ler, `award-evidence`, `frankenstein-demo`, `player-win64-r3`.

### Aşama 2 — Unreal görsel doğruluğu (videodan önce)
- Her örnek dünya için çizimdeki öğe listesini (scene.json) Unreal’da üretilen aktörlerle karşılaştıran bir kontrol scripti yazarım. İlk adımda kamp nehri/köprüsünün, parkur evlerinin, pazar tarlası ve kuyusunun neden eksik veya okunaksız olduğunu teşhis ederim (çıkarım mı, katalog mu, kamera mı).
- Eksikleri düzeltirim. Öğeler oyuncu yüksekliğinden okunur olsun: daha büyük ölçek, kontrast, ışık.
- Hedef: video ve sitede gösterilen her dünyada çizimdeki her ana öğe Unreal karesinde seçilebilsin.

### Aşama 3 — Kiro’yu görünür ve gerçek kıl
- Kiro IDE’de `unreal-mcp` ve `sketch-world` bağlantısını doğrularım (`kiro` CLI mevcut). Level Doctor akışını gerçekten Kiro’da çalıştırırım: inspect → playtest → preview → kullanıcı onayı → retest. İki job ID kaydedilir.
- Ekran kaydını kullanıcı alır. Ben adım adım betik, prompt’lar ve gerekirse `os error 2` hatasının düzeltmesini hazırlarım.
- Videoya ve siteye spec, hook ve steering ekranları eklenir.

### Aşama 4 — Yeni film (2:00–2:40, YouTube)
- **Senaryo:** 0–12 sn sonuç kancası (köprü çöker → onarılır → karakter geçer). Ardından kâğıt → Studio → Unreal, Kiro Level Doctor, yeniden çizim + ev korunur, gece/haunted, kapanış.
- **Kamera:** mevcut `cinematic-engine` + `cut_film.py` hattına hareketli kamera eklerim:
  - CineCamera spline/dolly yolları,
  - orbit,
  - oyuncu arkasından takip,
  - drone sweep,
  - çizimden Unreal’a match-cut geçişi.
  - Her çizimdeki ana öğeler planda gösterilir ve metin etiketiyle işaretlenir.
- **Müzik:** Frankenstein/gotik tonda telifsiz bir parça. Seçenekler: `score.py`’yi minör anahtarda, org/çello, theremin benzeri lead ve gök gürültüsü/elektrik efektleriyle yeniden yazmak; ya da CC0/CC-BY bir parça (lisans kaydıyla).
- Jüri e-postasındaki kurallar: ilk 15 sn’de çalışan ürün, bekleme yok, canlı yazma yok, ekranda metin, Kiro ekranda.

### Aşama 5 — Tek birleşik site (Cloudflare Pages, mevcut proje `sketch-world-frankenstein`)
- Tek sayfa, tek tasarım: Classic Monster Lab görsel dili (fayanslı lab duvarı, bakır boru + 4 ampul, canavar SVG, Creepster başlık) yeni sitenin içeriğiyle birleşir (5 dünya galerisi, Sketch/Studio/Unreal sekmeleri, playtest kanıtı, film).
- Bölümler:
  - Hero + gömülü YouTube videosu
  - “Canavarın parçaları” (teknoloji haritası)
  - Dünyalar
  - Kırılma ve onarım (playtest)
  - Kiro ile nasıl yapıldı
  - Repo/indir
- Mümkünse Studio’nun 16 adımlı kayıtlı demosu ayrı link değil, sayfa içi bölüm olur.
- `demo/build_demo.py` ve `demo/frankenstein.py` tek builder + tek manifest olarak birleştirilir. Yayın `publish_pages.py --update` ile ve yeni token ile yapılır.
- Jüri e-postasındaki “hafif yaramaz ama yönlendiren arayüz” isteği: canavar rehber konuşma balonları ve esprili hata mesajları.

### Aşama 6 — Teslim paketi
- README, DEVPOST, KIRO.md ve DEMO_SCRIPT güncellenir:
  - Doğru film ve site linki,
  - Kiro özellikleri isimleriyle,
  - “Built With”,
  - tek test sayısı.
- Windows player zip, GitHub Release olarak yüklenir.
- Repo public yapılır (kullanıcı onayıyla). Kontroller: `.kiro` kökte ve izleniyor, LICENSE MIT. Gizli pencerede site, video ve repo açılış testi.
- Opsiyonel: blog bonusu (dev.to).

## Doğrulama
- `pytest` (bütün test klasörleri), `demo/validate_frankenstein.py` ve `validate_demo.py` (Chromium, masaüstü ve mobil).
- Unreal otomasyon testleri ve dünyalar için çizim↔Unreal öğe karşılaştırma raporu.
- Film için `ffprobe`: süre < 3:00, 1080p. Kare kontak sayfasını gözle kontrol ederim.
- Yayından sonra pages.dev’de gizli pencere ve link taraması. Repo’da secret taraması.
