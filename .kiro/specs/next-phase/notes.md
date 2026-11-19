# Notes kept as written (19 Nov 2026)

The assessment below is the orchestrator's answer to the user's question "does the project look like something, does it work, does it fit Frankenstein, can it win?". It is copied without changes. Requirements derived from it are in `requirements.md`.

User's instructions with it (Turkish, paraphrased): note these and the bridge problem in a Kiro-appropriate file; do not change them; start after the overnight workflow finishes; real drawing tests and demo videos come last, in the final days; until then the priority is to improve the product as much as possible.

---

Kısaca: yön doğru. Frankenstein kategorisine gerçekten uyuyor ve bir hackathon projesi için alışılmadık derecede uçtan uca çalışıyor. Ama bugün teslim etsek kazanmazdık. Kazandıracak üç şey hâlâ eksik: gerçek bir kâğıt çizimi, demo videosu ve cilalı arayüz.

**Güçlü taraflar (jüri kriterlerine göre):**
- **Frankenstein uyumu güçlü.** Birbirine benzemeyen yedi teknoloji var ve her biri gerçek bir iş yapıyor: OpenCV kesin ölçü, SAM 3.1 maskeler, Gemma okuma ve denetim, Unreal C++ fizik, PPO test karakteri, iki MCP sunucusu (bizimki ve Unreal'ın kendisi), Reflex arayüz. "Uyumsuz parçalardan beklenmedik güçte bir şey" tanımına birebir uyuyor.
- **Döngü gerçekten çalışıyor.** Çizim → dünya → RL testi → çizim revizyonu → karakter düşüyor → Kiro düzeltiyor → geçiyor. Her adımın gerçek motor kanıtı var. Çoğu hackathon projesi bunun ilk adımında kalır.
- **Kiro kullanımı derin** (Implementation kriteri). Spec'ler, üç tür steering, hook'lar, MCP, özel agent, workflow ve bellek kullanılıyor, hepsi `docs/KIRO.md`'de belgeli. Kiro'nun kendisinin MCP üzerinden dünyayı test edip düzeltmesi, bu kriterde çok az projenin gösterebileceği bir şey.
- **Bugünkü işle görünüm de düzeldi.** Kıvrımlı nehir, gerçek şekilli göl ve orman, ufuk, pencereli evler geldi. Hâlâ low-poly, ama artık blockout değil, oyun sahnesine benziyor.

**Zayıf taraflar (açık konuşuyorum):**
1. **Gerçek el çizimi yok, en büyük risk bu.** Ürünün vaadi "kâğıda çiz". Şu ana kadarki bütün ölçümler kodla çizilmiş ya da yapay zekâyla üretilmiş görsellerde yapıldı. Gerçek kalem çizgisi ve telefon fotoğrafında doğruluk büyük ihtimalle düşecek. Bunu jüriden önce bizim görmemiz lazım.
2. **Demo videosu yok.** Sunum puanın %20'si, "Best Demo" ödülü de buna bakıyor. Jürinin projeyi kurup çalıştırma ihtimali düşük, çünkü UE 5.8, 16 GB GPU ve izinle indirilen SAM ağırlıkları gerekiyor. Yani pratikte video projenin kendisi yerine geçecek.
3. **Arayüz hâlâ laboratuvar defteri gibi.** Tasarım puanı da %20. Bu FEAT-006'da düzelecek.
4. **Yenilik tek başına "çizimden 3D sahne" olamaz,** çünkü Tencent'in Sketch2Scene çalışması var. Bizim yeniliğimiz döngüde: revizyonlar elle yapılan düzenlemeleri koruyor, her revizyonu bir RL karakteri test ediyor, agent dünyayı düzeltiyor. Video ve yazı bu farkı öne çıkarmalı.
5. **"Neden RL?" sorusu gelecek.** Cevabımız hazır ve dürüst: karakter fizikle, bir oyuncu gibi hareket ediyor; kod yazmadan her çizilen dünyada çalışıyor; yeni mekaniği öğrenebiliyor (zıplama). Ama öğrenilmiş politika elle yazılmış referansı geçmiyor; bunu biz söylemezsek jüri bulur.
6. **Teslim kuralı riski:** Kurallar "çalışan uygulamanın URL'si" istiyor. Masaüstü bir Unreal uygulaması için ne vereceğimize karar vermemiz lazım. Seçenekler: sadece repo + video, paketlenmiş bir build ya da stüdyonun kayıtlı sonuçlarla çalışan bir web demosu.

**Kazanmak için kalan iki haftada öncelik sırası:**
1. **Gerçek çizim (sen):** Kâğıda 2–3 lejantlı çizim yap, telefonla fotoğrafla. Ben ölçerim ve kırılan yerleri düzeltiriz. Bu her şeyin önünde.
2. **Workflow'un bitirmesi:** Animasyonlu karakter, tek ekran stüdyo, tür seçme ve onay ekranı, canlı editör, playtest raporu.
3. **Demo videosu:** Senaryo hazır (`docs/DEMO_SCRIPT.md`). En vurucu an şu: kâğıtta nehri genişletiyorsun, karakter suya düşüyor, Kiro köprüyü uzatıyor, karakter geçiyor.
4. **Teslim metinleri ve "çalışan uygulama" kararı.**

Özetle iskelet ve teknik derinlik kazanacak seviyede. Sonucu belirleyecek olan, gerçek kâğıtla çekilmiş, iyi kurgulanmış 3 dakikalık video olacak.

---

**User's correction to the order above:** the real drawing (item 1) and the demo video (item 3) move to the final days. Until then: develop and improve the product as much as possible.
