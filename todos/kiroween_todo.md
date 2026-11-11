# TODO — Çizimden Oynanabilir Dünyaya
**Kiroween 2026 · Frankenstein kategorisi**  
Son teslim: 5 Aralık 2026 01:00 TSİ

---

## 1️⃣ ÖNCE BU (İlk 48 saat)

### Unreal Engine Kurulum
- [ ] Unreal Engine 5.x kurup çalıştır (Windows 11)
- [ ] Boş Third Person şablonu ile proje oluştur
- [ ] Temel Actor blueprint'i oluştur: Room, Door, Floor

### Veri Sözleşmesi
- [ ] Seviye grafiği JSON şemasını yaz (`schemaVersion`, `rooms`, `doors`, `entry`, `exit`)
- [ ] Örnek JSON dosyası: 3 oda, 2 kapı, 1 giriş, 1 çıkış
- [ ] Şema doğrulama fonksiyonu + birim testleri

### İlk Playable (UNREAL)
- [ ] **Python/Blueprint ile JSON okuma** → Unreal Editor'e import
- [ ] **Unreal'da proceduralActors spawn et:** basit kutu geometrisi (StaticMesh veya ProceduralMesh)
- [ ] Her oda ve kapı için `sourceId` tag'i ekle
- [ ] BFS ile giriş→çıkış rota kontrolü (Python/Blueprint)
- [ ] **Unreal'da test:** Third Person karakteri spawn et, WASD ile yürü, çıkışa ulaş

---

## 2️⃣ KROKI → VERİ (Unreal Editor Tool / Plugin)

### Görsel İşleme
- [ ] **Unreal Editor Utility Widget** veya **Python script** ile PNG/JPEG yükle
- [ ] Kontur çıkarımı (OpenCV Python binding veya C++)
- [ ] Oda sınırlarını tespit et
- [ ] Kapı bölgelerini belirle
- [ ] Görsel model/LLM entegrasyonu: el yazısı etiketleri oku (`START`, `EXIT`, oda adları)

### Kullanıcı Doğrulama (Unreal Editor UI)
- [ ] **Editor Utility Widget** ile belirsiz eşleşmeleri göster
- [ ] Kullanıcı tek tıkla doğru eşleşmeyi seçsin
- [ ] Onaylandıktan sonra JSON üret → Unreal'a aktar

---

## 3️⃣ ARTIMLI GÜNCELLEME (Unreal Level'da)

### Akıllı Güncelleme
- [ ] **Unreal Level'daki mevcut Actorları tara** (`GetAllActorsWithTag`)
- [ ] ID eşleştirme: önceki grafik ile yeni grafiği karşılaştır
- [ ] Diff hesapla: hangi oda/kapı değişti, hangisi aynı?
- [ ] **Yalnızca değişen Unreal Actorları güncelle:** `SetActorLocation`, `SetActorScale3D`
- [ ] Değişmeyen actorları olduğu gibi bırak
- [ ] **Kritik test (R-03):** Kapıyı kapat → tekrar içe aktar → Unreal Outliner'da actor sayısı artmamalı

### Elle Düzenleme Koruma (Unreal Actor Tags)
- [ ] Üretilen actorlar **`sourceId` tag'i ile işaretli** (`Tags` array)
- [ ] Kullanıcının Unreal Editor'de eklediği dekor **farklı tag** (`ManualDecor`)
- [ ] Güncelleme yalnızca `sourceId` olan actorları dokunur, `ManualDecor` tag'li actorlar korunur

---

## 4️⃣ OYNANAB İLİRL İK TESTİ (Unreal)

### Rota Doğrulama
- [ ] Grafik seviyesinde BFS: açık kapılardan geçerek giriş→çıkış (Python/Blueprint)
- [ ] **Unreal NavMesh** ile erişilebilirlik kontrolü
- [ ] **Unreal geometri kontrolü:** `CapsuleComponent` geçişi, spawn boşluğu (`LineTrace`)
- [ ] Kapalı rota uyarısı (hata değil, bilgi) → **Unreal Editor'de widget göster**
- [ ] Alternatif rota varsa **Unreal Level'da debug line ile çiz**

### Fiziksel Test (Unreal Playtest)
- [ ] **Unreal Third Person Character** veya basit **AI Controller** ile test
- [ ] Girişten başla, kapılardan geç, çıkışa ulaş
- [ ] **Unreal UMG widget** ile başarı/başarısızlık sonucunu göster
- [ ] **Play in Editor (PIE)** ile canlı test

---

## 5️⃣ KİRO ENTEGRASYONU

### Yapılandırılmış Geliştirme
- [ ] `.kiro/steering/` → proje haritası, **Unreal Engine sürümü (5.x)**, koordinat kuralları, **Unreal Python API kullanımı**
- [ ] `requirements.md` → kullanıcı gereksinimleri, her biri ID'li (R-01, R-02...)
- [ ] `design.md` → sistem mimarisi, **Unreal Actor yönetimi**, grafik farkı algoritması
- [ ] `tasks.md` → uygulanabilir alt görevler, gereksinim ID'lerine bağlı

### Otomasyon
- [ ] `.kiro/hooks/` → PostFileSave: şema veya **Unreal Blueprint** değişince doğrulama koş
- [ ] Hook → **Unreal Python script** ile test başarısız olursa hata göster
- [ ] README'de test komutunu yaz: `UnrealEditor-Cmd.exe -run=pythonscript ...`

### Kiro MCP Araçları (bonus)
- [ ] **MCP Tool 1:** `parse_sketch` — görsel modeli çağır, JSON döndür
- [ ] **MCP Tool 2:** `import_to_unreal` — JSON'u Unreal Level'a aktar
- [ ] **MCP Tool 3:** `test_playability` — Unreal'da rota kontrolü + playtest çalıştır

### Custom Agent (bonus)
- [ ] Agent'a seviye sözleşmesi ve **Unreal test komutu**nu ver
- [ ] PR incelemesi: **Unreal Actor Tag** kurallarını kontrol etsin
- [ ] Örnek: oda adı değişince yanlış ID eşleşmesi yakalamalı

---

## 6️⃣ DAĞITIM VE DEMO (Unreal Packaged Build)

### Build
- [ ] **Unreal Engine:** Packaging Settings → Windows 64-bit
- [ ] **Package Project** → `.exe` dosyası oluştur
- [ ] İlk açılışta çalışan örnek: kroki seç → düzenle → **Unreal Level'da yürü**
- [ ] Kurulum adımları README'de: `.exe` çalıştır, örnek haritayı seç

### Demo Akışı (Unreal'da)
- [ ] **Sahne 1:** Basit 3 odalı Unreal Level, tüm kapılar açık → Third Person karakter geçer
- [ ] **Sahne 2:** Bir kapıyı kapat (JSON değiştir, reimport) → **Unreal'da** karakter çıkışa ulaşamaz
- [ ] **Sahne 3:** Alternatif rota açıldı → **Unreal NavMesh** ile yeni yol, karakter geçer
- [ ] **Sahne 4:** Nehir genişlet / köprü kısa → **Unreal'da physics** ile karakter düşer

### Devpost Başvurusu
- [ ] Video (2-3 dk): canlı çizim → **Unreal Editor'de import** → **Unreal dünya** → güncelleme → **Unreal'da playtest**
- [ ] README: **Unreal Engine sürümü**, nasıl çalıştırılır, hangi özellikler var, Kiro entegrasyonu kanıtı
- [ ] Jüri için Kiro kullanım izleri:
  - Spec dosyaları
  - Hook yapılandırması (PostFileSave → **Unreal Python test**)
  - Gereksinim → commit → **Unreal test** izi
  - İlk serbest istem vs. spec+steering karşılaştırması (zaman ölçümlü)

---

## 7️⃣ TEST PAKETİ

- [ ] **Test 1:** Açık tek rota
- [ ] **Test 2:** Kilitli kapı
- [ ] **Test 3:** Alternatif rota
- [ ] **Test 4:** Yanlış/eksik etiket → kullanıcı düzeltir
- [ ] **Test 5:** Aynı girdiyi tekrar içe aktar → actor sayısı sabit
- [ ] **Test 6:** Manuel dekor eklenmiş sahneyi güncelle → dekor korunur

---

## 8️⃣ ÖLÇÜMLER (Kiro kanıtı için)

### Vaka Karşılaştırması
- [ ] **Görev A:** Serbest istemle yap
- [ ] **Görev B:** Spec + steering + hook ile yap
- [ ] Ölçülenler:
  - İnsan çalışma süresi
  - Yeniden istem sayısı
  - İlk geçen test süresi
  - Sonradan bulunan hata sayısı
- [ ] Ham log'u sakla

---

## ✅ BİTİŞ KRİTERİ

Proje tamamlandı sayılır eğer:

1. ✅ El çizimi bir harita **Unreal Engine'de yürünebilir Level'a** dönüşüyor
2. ✅ Haritada bir kapıyı değiştirip tekrar içe aktarınca **Unreal'da yalnızca o Actor** güncelleniyor
3. ✅ Kullanıcının **Unreal Editor'de eklediği dekor** korunuyor
4. ✅ **Unreal Third Person Character** girişten çıkışa hareket testi yapabiliyor
5. ✅ Kapalı rota tespit ediliyor ve **Unreal Editor'de widget ile** gösteriliyor
6. ✅ **Windows'ta Unreal .exe packaged build** kurulum + çalıştırma başarılı
7. ✅ Kiro kullanımı belgelerde görünüyor (spec, hook, **Unreal Python test** izi)

---

## 📅 ZAMAN ÇİZELGESİ

| Gün | Görev |
|-----|-------|
| 1-2 | **Unreal kurulum** + veri sözleşmesi + elle JSON → **Unreal Actor spawn** |
| 3-5 | Kroki → JSON (görsel işleme + model) + **Unreal Editor tool** |
| 6-8 | Artımlı güncelleme + **Unreal Actor Tag** ile ID eşleştirme |
| 9-11 | **Unreal NavMesh** + oynanabilirlik testi + rota kontrolü |
| 12-14 | Kiro entegrasyonu (spec, hook, **Unreal Python test**, MCP) |
| 15-17 | **Unreal Package Build**, demo, video |
| 18-20 | Devpost başvurusu + jüri hazırlığı |
| 21 | Son kontroller + teslim |

---

## 🚨 RİSKLER

| Risk | Azaltma |
|------|---------|
| Görsel model yanlış okuyor | **Unreal Editor Utility Widget** ile kullanıcı doğrulama UI'ı kritik |
| ID eşleştirme karmaşık | Basit konum+komşuluk kuralıyla başla, **Unreal Actor Tags** kullan |
| **Unreal Python API karmaşık** | Basit Blueprint ile başla, Python sonra ekle |
| **Unreal Package Build gecikiyor** | **Editor Utility Tool** ile test et, paket sonra |
| RL entegrasyonu zor | Basit **Unreal AI Controller** ile başla, RL opsiyonel |
| Kiro ölçümü eksik | En az 2 görev karşılaştırması + log |

---

**NOT:** İlk 48 saatte **Unreal Engine kurulumu** + veri sözleşmesi + **elle JSON'dan Unreal Actor spawn** + **ilk playable** hazır olmazsa plan revize edilmeli.

---

## 🎮 UNREAL ENGINE ÖZETİ

Bu proje **tamamıyla Unreal Engine'de çalışıyor:**

- ✅ **Input:** Kroki PNG/JPEG → JSON
- ✅ **Processing:** Python/Blueprint ile JSON parse
- ✅ **Output:** Unreal Level'da SpawnActor (StaticMesh/ProceduralMesh)
- ✅ **Update:** Unreal Outliner'da mevcut Actorları bul, güncelle
- ✅ **Test:** Unreal Third Person Character veya AI Controller ile playtest
- ✅ **UI:** Unreal Editor Utility Widget veya UMG
- ✅ **Build:** Unreal Package → Windows .exe

**Tarayıcı demosu (`demo.html`) sadece konsept gösterimi — gerçek ürün Unreal Engine.**
