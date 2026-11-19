# Ã‡izimden oynanabilir dÃ¼nyaya â€” uygulama TODO'su

Bu plan kullanÄ±cÄ±nÄ±n dÄ±ÅŸ mekÃ¢n fikrine aittir: arazi, orman, nehir, yol, ev, kÃ¶prÃ¼ ve yÃ¼kseklik. Odaâ€“kapÄ± yaklaÅŸÄ±mÄ± kapsam dÄ±ÅŸÄ±dÄ±r.

## Ä°lk C++ MVP ilerlemesi

- [x] `unreal/SketchWorld/` altÄ±nda baÄŸÄ±msÄ±z Unreal 5.8.4 C++ projesi oluÅŸturuldu ve derlendi.
- [x] Metre cinsinden aÃ§Ä±k dÃ¼nya sÄ±nÄ±rÄ± ve nesne geometrisi kullanan iki elle yazÄ±lmÄ±ÅŸ JSON hazÄ±rlandÄ±. Ä°lk alan 100 Ã— 75 metre; gÃ¶rÃ¼ntÃ¼den tahmin edilmedi.
- [x] Zemin, dÃ¼z nehir, kutu ev ve kÃ¶prÃ¼ gerÃ§ek Unreal actor/component'lerine dÃ¶nÃ¼ÅŸÃ¼yor. Materyaller uygulamanÄ±n kataloÄŸundan yÃ¼kleniyor.
- [x] KÃ¶prÃ¼ uzunluÄŸu 18 â†’ 24 metre revizyonunda aynÄ± actor gÃ¼ncelleniyor; ilk yÃ¼kleme 4 yeni entity, revizyon 0 yeni/1 gÃ¼ncellenen/3 deÄŸiÅŸmeyen entity.
- [x] Ä°lgisiz revizyonda evin elle deÄŸiÅŸen Ã§atÄ± materyali ve ayrÄ± manuel dekor korunuyor; tekrar yÃ¼kleme kopya Ã¼retmiyor.
- [x] Motor iÃ§indeki iki otomatik test Ã¶lÃ§ek, sÄ±nÄ±r, katalog doÄŸrulamasÄ±, kimlik, koruma ve Ã§arpÄ±ÅŸma sorgularÄ±nÄ± doÄŸruluyor.
- [x] GerÃ§ek Unreal render'Ä±nda ilk ve revize sahne gÃ¶rÃ¼ntÃ¼lendi; kaynak JSON'un Ã¶lÃ§Ã¼lÃ¼ yerleÅŸim PNG'si de hazÄ±rlandÄ±.
- [x] GerÃ§ek CharacterMovement'e betik hareket girdisi verilerek kÃ¶prÃ¼ Ã¼zerinden X=22 â†’ 70 metre yÃ¼rÃ¼yÃ¼ÅŸ doÄŸrulandÄ±; kÃ¶prÃ¼ temasÄ± var, havada kalma yok. KayÄ±t 11.732 saniye (2 saniye hazÄ±rlÄ±k dahil); RL deÄŸildir.
- [ ] GÃ¶rsel model Ã§Ä±ktÄ±sÄ±nÄ± bu C++ sÃ¶zleÅŸmesine baÄŸla; ham bbox'larÄ± Ã¼retime hazÄ±r geometri sayma.
- [ ] Genel override/Ã§atÄ±ÅŸma Ã§Ã¶zÃ¼mÃ¼, poligon/spline geometri, arazi yÃ¼ksekliÄŸi ve RL entegrasyonunu tamamla. YukarÄ±daki ilk Ã¶rnek bu kapsamlarÄ±n bitiÅŸi deÄŸildir.

Tekrar komutlarÄ± ve kapsam: `unreal/SketchWorld/README.md`. KanÄ±tlar: `unreal/SketchWorld/Validation/`.

## Metre Ã¶lÃ§eÄŸi ve iki Ã§izim revizyonu

- [x] KullanÄ±cÄ±nÄ±n geniÅŸlik/yÃ¼kseklik deÄŸerlerini metreyle girdiÄŸi CLI ve Ã¶lÃ§ek Ã§Ã¶zÃ¼mleme sÃ¶zleÅŸmesi eklendi.
- [x] Ä°ki kontrollÃ¼ Ã§izimde el yazÄ±sÄ± fontlu `WORLD: 50 m x 30 m` notu yerel Gemma tarafÄ±ndan okundu; 50 Ã— 30 metre gerÃ§ek Unreal koordinatlarÄ±na aktarÄ±ldÄ±.
- [x] KullanÄ±cÄ± tercihi / gÃ¶rsel Ã¶lÃ§Ã¼ notu ayrÄ±ldÄ±; Ã§eliÅŸkide aÃ§Ä±k seÃ§im isteniyor, eksik Ã¶lÃ§Ã¼ uydurulmuyor.
- [x] AynÄ± gÃ¶rÃ¼ntÃ¼ verisi iÃ§in aÃ§Ä±k kullanÄ±cÄ± seÃ§imi 100 Ã— 60 metreye taÅŸÄ±ndÄ±; merkez, kÃ¶prÃ¼ uzunluÄŸu ve arazi boyutu C++ actorlarÄ±nda doÄŸrulandÄ±.
- [x] Ä°ki PNG'nin geometri kayÄ±tlarÄ±ndan kaynak deÄŸiÅŸikliÄŸi Ã§Ä±karÄ±ldÄ±: nehir 6 â†’ 14 metre. BaÄŸÄ±mlÄ± zeminle birlikte 2 actor gÃ¼ncellendi; ev ve kÃ¶prÃ¼ kimlikleri/elle Ã§atÄ± materyali korundu.
- [x] GÃ¶rseldeki harita Ã§erÃ§evesi baÅŸlÄ±k/kenar boÅŸluklarÄ±ndan ayrÄ±ldÄ±; metre/piksel eÅŸlemesi kaydedildi.
- [x] Modelin yanlÄ±ÅŸ kÃ¶prÃ¼ geÃ§iÅŸi yorumundan ayrÄ± olarak, kod her uÃ§ta 2.5 metre boÅŸluk hesapladÄ±; Unreal Ã§arpÄ±ÅŸma sorgusu gerÃ§ek boÅŸluÄŸu doÄŸruladÄ±.
- [x] Yerel model promptu, ham cevaplar, renk/malzeme Ã¶nerisi ve nesne aÃ§Ä±klamalarÄ± saklandÄ±. Materyal Ã¼retimde uygulama kataloÄŸundan seÃ§iliyor.
- [ ] KullanÄ±cÄ±ya dÃ¶nÃ¼k gÃ¶rsel yÃ¼kleme/Ã¶lÃ§Ã¼ onay ekranÄ±nÄ± ekle; mevcut deney CLI Ã¼zerinden kontrollÃ¼ girdilerle Ã§alÄ±ÅŸÄ±yor.
- [ ] GerÃ§ek insan el Ã§izimi ve kÃ¢ÄŸÄ±t fotoÄŸrafÄ±nda OCR, hizalama ve geometriyi ayrÄ± veriyle Ã¶lÃ§. Mevcut Ã¶rnekler kodla Ã§izilmiÅŸ, sabit paletli ve tek nesne/tÃ¼r iÃ§eren diyagramlardÄ±r.
- [ ] AynÄ± tÃ¼rden Ã§oklu nesne iÃ§in genel kimlik eÅŸleÅŸtirme ve silme/taÅŸÄ±ma belirsizliÄŸi Ã§Ã¶zÃ¼mÃ¼nÃ¼ geliÅŸtir.
- [ ] 3D gÃ¶rsel kaliteyi ve asset Ã§eÅŸitliliÄŸini sonraki aÅŸamada ele al; bu deneyde yalnÄ±z Ã¶lÃ§ek ve deÄŸiÅŸiklik doÄŸrulandÄ±.

AyrÄ±ntÄ±lÄ± sonuÃ§: `experiments/sketch_revision/RESULTS.md`. Ã‡alÄ±ÅŸtÄ±rma: `experiments/sketch_revision/README.md`.

## Image generation ile serbest Ã§izim gÃ¶rÃ¼nÃ¼mÃ¼ â€” iki test

- [x] YerleÅŸik image_gen aracÄ±yla kalem dokulu bir kroki ve nehir geniÅŸletilmiÅŸ revizyonu Ã¼retildi; her biri yerel Gemma'ya bir kez verildi.
- [x] Ä°ki girdide 50 Ã— 30 metre notu ve dÃ¶rt nesne tÃ¼rÃ¼ okundu. Ä°kinci girdide kÃ¶prÃ¼ baÄŸlantÄ±sÄ± yanlÄ±ÅŸ yorumlandÄ±; kutularda konum hatalarÄ± gÃ¶zlendi.
- [x] Eski sabit RGB Ã§Ä±karÄ±mÄ± iki gÃ¶rselde de baÅŸarÄ±sÄ±z oldu. Basit renk tonu kÃ¶prÃ¼ adayÄ± da gÃ¼venilmez bulundu ve reddedildi; otomatik Unreal Ã¼retimine gÃ¶nderilmedi.
- [x] Ãœretim/model yÃ¼kleme/istek sÃ¼releri ve ham yanÄ±tlar kaydedildi; model test sonunda VRAM'den Ã§Ä±karÄ±ldÄ±.
- [ ] Daha dayanÄ±klÄ± segmentasyon ve kullanÄ±cÄ±ya sÄ±nÄ±r dÃ¼zeltme/onay yÃ¼zeyi ekle. Bu AI gÃ¶rselleri gerÃ§ek insan Ã§izimi/fotoÄŸrafÄ± deÄŸerlendirmesinin yerine geÃ§mez.

Rapor: `experiments/imagegen_probe/RESULTS.html`. Ä°ki gÃ¶rselin Ã¼retim ve dÃ¼zenleme promptlarÄ± `artifacts/generation.json` iÃ§inde.

- [x] `true_bridge_spans_river = model_true AND birinci_uÃ§_kara_temasÄ± AND ikinci_uÃ§_kara_temasÄ±` kuralÄ± eklendi. Tek bÃ¼yÃ¼k terrain kutusu yerine nehir kutusundan tÃ¼retilen karÅŸÄ± kÄ±yÄ± kutularÄ± ve kÃ¶prÃ¼ uÃ§ bantlarÄ± kullanÄ±lÄ±yor.
- [x] A Ã¶rneÄŸi true, B Ã¶rneÄŸi false verdi; tek taraflÄ± temas/dikey kÃ¶prÃ¼/eksik veri dahil 8 birim testi geÃ§ti. Ham model JSON'u korunuyor; sonuÃ§lar ayrÄ± `checked.json` dosyalarÄ±nda.
- [x] Rapor Ã§evrimdÄ±ÅŸÄ±, gÃ¶rselleri gÃ¶mÃ¼lÃ¼ HTML'e taÅŸÄ±ndÄ±; kÄ±yÄ± ve uÃ§ kutularÄ± aÃ§Ä±lÄ±p kapatÄ±labiliyor.
- [ ] Bu kutu yaklaÅŸÄ±mÄ±nÄ± kÄ±yÄ± poligonu/maske kontrolÃ¼yle gÃ¼Ã§lendir. Ã–zellikle kÄ±vrÄ±mlÄ± nehirde global bbox yanlÄ±ÅŸ ret Ã¼retebilir; bu alan fiziksel geÃ§iÅŸ kanÄ±tÄ± deÄŸildir.

## 1. Hedef

KuÅŸbakÄ±ÅŸÄ± Ã§izimden dÃ¼zenlenebilir bir Unreal dÃ¼nyasÄ± Ã¼retmek; Ã§izim revizyonlarÄ±nÄ± kullanÄ±cÄ±nÄ±n elle yaptÄ±ÄŸÄ± iÅŸleri koruyarak uygulamak ve dÃ¼nyayÄ± eÄŸitilmiÅŸ bir RL karakteriyle gerÃ§ekten sÄ±namak.

## 2. Neden bu hedef?

DeÄŸer, ilk sahne Ã¼retiminden sonra Ã§izerek geliÅŸtirmeye devam edebilmek ve oluÅŸan dÃ¼nyada gerÃ§ek hareket sorunlarÄ±nÄ± gÃ¶rebilmektir. GÃ¶rsel model yorumlama bileÅŸenidir; sahne yÃ¶netimi ve test sonucu bizim doÄŸrulanabilir sistemimizden gelir.

## 3. BaÅŸarÄ± Ã¶lÃ§Ã¼tleri ve gereksinimler

- **R-01 / Ã‡izim:** Desteklenen Ã§izimde arazi, orman, nehir, yol, ev ve kÃ¶prÃ¼ yorumlanÄ±r; sÄ±nÄ±r ve etiketler kullanÄ±cÄ±ya gÃ¶sterilip dÃ¼zeltilebilir.
- **R-02 / Ãœretim:** OnaylÄ± sahne verisi Unreal'da dÃ¼zenlenebilir, Ã§arpÄ±ÅŸmasÄ± olan nesnelere dÃ¶nÃ¼ÅŸÃ¼r; oyuncu dÃ¼nyada yÃ¼rÃ¼r.
- **R-03 / Revizyon:** Nehir geniÅŸliÄŸi deÄŸiÅŸince ilgili su/geometri ve baÄŸÄ±mlÄ± geÃ§iÅŸ kontrolleri gÃ¼ncellenir; ilgisiz nesne kimlikleri korunur. AynÄ± revizyon tekrar uygulanÄ±nca nesne Ã§oÄŸalmaz.
- **R-04 / Elle dÃ¼zenleme:** Evin elle deÄŸiÅŸtirilmiÅŸ Ã§atÄ±sÄ±, orman/nehir revizyonunda korunur. AynÄ± Ã¶zelliÄŸi iki kaynak deÄŸiÅŸtirirse aÃ§Ä±k Ã§atÄ±ÅŸma gÃ¶sterilir; geri alma Ã§alÄ±ÅŸÄ±r.
- **R-05 / RL testi:** Ã–ÄŸrenilmiÅŸ politika karakterin hareket aksiyonlarÄ±nÄ± gerÃ§ekten Ã¼retir; sahne/politika sÃ¼rÃ¼mÃ¼, baÅŸlangÄ±Ã§, yol, dÃ¼ÅŸme, takÄ±lma, sÃ¼re ve hedef sonucu kaydedilir.
- **R-06 / KanÄ±t:** KÃ¶prÃ¼yÃ¼ sÄ±nayan test kÃ¶prÃ¼ giriÅŸâ€“tabliyeâ€“Ã§Ä±kÄ±ÅŸ kontrol noktalarÄ±nÄ± izler; baÅŸka yoldan hedefe gitmek kÃ¶prÃ¼ baÅŸarÄ±sÄ± deÄŸildir. Ajan baÅŸarÄ±sÄ±zlÄ±ÄŸÄ± geÃ§ilmezlik kanÄ±tÄ± sayÄ±lmaz.
- **R-07 / Kiro:** GeliÅŸtirmede gerÃ§ek spec, steering, hook ve gereksinimâ†’test izi vardÄ±r. ÃœrÃ¼n iÃ§inden MCP ile sahne okuma/deÄŸiÅŸtirme/test kullanÄ±mÄ± ayrÄ± doÄŸrulanÄ±r.
- **R-08 / Teslim:** Belirlenen Windows ortamÄ±nda tekrarlanabilir kurulum ve Ã§alÄ±ÅŸan test build/araÃ§ eriÅŸimi; Ä°ngilizce aÃ§Ä±klama, aÃ§Ä±k kaynak repo ve gerÃ§ek uÃ§tan uca video.
- **R-09 / GÃ¶rÃ¼nÃ¼ÅŸ ve kaynak:** Nesne aÃ§Ä±klamasÄ±, Ã§izimde gÃ¶zlenen renk, istenen yÃ¼zey/malzeme ve bunlarÄ±n kaynaÄŸÄ± ayrÄ± saklanÄ±r. Ã–zgÃ¼n kullanÄ±cÄ± istemi deÄŸiÅŸtirilmeden ilgili Ã§izim revizyonuna baÄŸlanÄ±r. GerÃ§ek Unreal materyalini bizim asset eÅŸleme sistemimiz seÃ§er; model dosya yolu Ã¼retmez.
- **R-10 / Fiziksel Ã¶lÃ§ek:** KullanÄ±cÄ± metre cinsinden dÃ¼nya geniÅŸliÄŸi/yÃ¼ksekliÄŸini girebilir veya Ã§izime yazabilir. Ã–lÃ§Ã¼ notunun model yorumu gÃ¶rÃ¼nÃ¼r tutulur; Ã§eliÅŸki kullanÄ±cÄ± kararÄ±yla Ã§Ã¶zÃ¼lÃ¼r. Harita koordinatlarÄ± seÃ§ilen Ã¶lÃ§Ã¼ye, ardÄ±ndan metreâ†’Unreal santimetre dÃ¶nÃ¼ÅŸÃ¼mÃ¼ne tabi tutulur.
- **R-11 / Ä°ki Ã§izim:** Ã–nceki ve yeni Ã§izimden doÄŸrulanmÄ±ÅŸ geometri karÅŸÄ±laÅŸtÄ±rÄ±lÄ±r; deÄŸiÅŸen kaynak nesneler ve baÄŸÄ±mlÄ±lÄ±klar ayrÄ±lÄ±r. Ä°lgisiz sahne nesneleri ve kullanÄ±cÄ± dÃ¼zenlemeleri korunur, etkilenen geÃ§iÅŸ testleri yeniden Ã§alÄ±ÅŸtÄ±rÄ±lÄ±r.

## 4. KÄ±sÄ±tlar ve aÃ§Ä±k kararlar

- Kontrol edilen makine: RTX 5070 Ti, 16303 MiB VRAM, yaklaÅŸÄ±k 31.7 GB RAM. Unreal+model+eÄŸitimin eÅŸzamanlÄ± bellek kullanÄ±mÄ± henÃ¼z Ã¶lÃ§Ã¼lmedi.
- Ollama yerel envanterinde `gemma4:12b` bulunuyor: 11.9B, Q4_K_M, vision capability. Bu bilgi kalite kanÄ±tÄ± deÄŸildir.
- Ä°lk gÃ¶rsel deney Ã¼Ã§ kontrollÃ¼ sentetik diyagramdÄ±r; gerÃ§ek el Ã§izimi/fotoÄŸraf baÅŸarÄ±sÄ±nÄ± temsil etmez. Model indirme ve eÄŸitim bu ilk deneyin parÃ§asÄ± deÄŸildir.
- DÃ¼nya Ã¶lÃ§eÄŸi ve yÃ¼kseklik kullanÄ±cÄ± tarafÄ±ndan belirtilir. Tek Ã¼stten gÃ¶rÃ¼nÃ¼ÅŸten kesin yÃ¼kseklik Ã§Ä±karÄ±ldÄ±ÄŸÄ± iddia edilmez.
- Unreal sÃ¼rÃ¼mÃ¼, eklenti uyumu ve editÃ¶r aracÄ± / baÄŸÄ±msÄ±z uygulama seÃ§imi ilk teknik denemede kesinleÅŸtirilecek. Unreal Python/editÃ¶r API'leri paketlenmiÅŸ runtime varsayÄ±lmayacak.
- RL projenin istenen iÅŸlevlerinden biridir. NavMesh veya sabit hareket betiÄŸi, RL'nin yerine tamamlandÄ± diye gÃ¶sterilmeyecek; karÅŸÄ±laÅŸtÄ±rma ve teÅŸhis iÃ§in kullanÄ±lacak.
- ResmÃ® son tarih: 5 AralÄ±k 2026 01.00 TSÄ°. SÃ¼re tahminleri ilk Ã¶lÃ§Ã¼len teknik denemelerden sonra yazÄ±lacak; henÃ¼z eÄŸitim sÃ¼resi taahhÃ¼dÃ¼ yok.

## 5. MantÄ±k sÄ±rasÄ±na gÃ¶re plan

### AÅŸama 0 â€” Yerel gÃ¶rsel modelin sÄ±nÄ±rÄ±nÄ± Ã¶lÃ§ (R-01)

- [x] Ollama model envanteri, capability, model kimliÄŸi ve quantization bilgisini kaydet.
- [x] Kodla koordinatlarÄ± bilinen dÄ±ÅŸ mekÃ¢n haritasÄ± Ã§iz; gerÃ§ek sÄ±nÄ±rlarÄ± ayrÄ± dosyada sakla.
- [x] Gemma'ya yalnÄ±z PNG ve aÃ§Ä±k koordinat sÃ¶zleÅŸmesi ver; gerÃ§ek cevaplarÄ± prompta koyma.
- [x] Ä°lk harita, geniÅŸletilmiÅŸ nehir ve kaydÄ±rÄ±lmÄ±ÅŸ harita iÃ§in ham yanÄ±tlarÄ± sakla.
- [x] Kutu IoU, merkez hatasÄ±, eksik/fazla nesne ve geÃ§ersiz koordinatlarÄ± hesapla.
- [x] KÃ¶prÃ¼â€“nehir iliÅŸkisini ve bilinen kaymanÄ±n takip edilmesini ayrÄ±ca deÄŸerlendir.
- [x] Girdi, gerÃ§ek/tahmin kutu PNG'leri, sÃ¼reler, token bilgisi ve terminal kaydÄ±nÄ± Ã¼ret.
- [x] Sonucu bu kÃ¼Ã§Ã¼k deneyin kapsamÄ±yla raporla; kutuyu poligon veya Unreal Ã¼retimi sayma.

**BittiÄŸinde:** ÃœÃ§ Ã§aÄŸrÄ±nÄ±n gerÃ§ek Ã§Ä±ktÄ±sÄ± ve gÃ¶rsel karÅŸÄ±laÅŸtÄ±rmasÄ± incelenmiÅŸ olmalÄ±. SonuÃ§ kÃ¶tÃ¼ ise eÄŸitim kararÄ± vermeden Ã¶nce hata tÃ¼rÃ¼ ayrÄ±ÅŸtÄ±rÄ±lmalÄ±.

**GerÃ§ekleÅŸen ilk deney:** Ortalama kutu IoU ilk haritada 0.586, geniÅŸ nehirde 0.435, kaydÄ±rÄ±lmÄ±ÅŸ haritada 0.643. GeniÅŸ nehirde yol eksik ve kÃ¶prÃ¼ iliÅŸkisi yanlÄ±ÅŸ; kaydÄ±rÄ±lmÄ±ÅŸ kÃ¶prÃ¼nÃ¼n IoU'su 0. Bu sonuÃ§lardan tam sahne Ã¼retimi veya gerÃ§ek Ã§izim baÅŸarÄ±sÄ± iddia edilmiyor. AyrÄ±ntÄ±: `experiments/ollama_sketch/RESULTS.md`.

### AÅŸama 1 â€” Unreal ve RL baÄŸlantÄ±sÄ±nÄ± erken sÄ±na (R-02, R-05, R-08)

- [ ] Kurulu Unreal sÃ¼rÃ¼mÃ¼nÃ¼ ve uygun eklenti sÃ¼rÃ¼mlerini doÄŸrula; sÃ¼rÃ¼mleri sabitle.
- [ ] Third Person karakteriyle kÃ¼Ã§Ã¼k bir elle kurulmuÅŸ araziâ€“kÃ¶prÃ¼ parkurunda yÃ¼rÃ¼.
- [x] Ä°lk gÃ¶zlemâ†’aksiyonâ†’reset dÃ¶ngÃ¼sÃ¼ Ã¶zel, yalnÄ±z yerel TCP baÄŸlantÄ±sÄ±yla Ã§alÄ±ÅŸtÄ±rÄ±ldÄ±; Schola/Learning Agents bu pilotta kullanÄ±lmadÄ±. Gymnasium + Stable Baselines3 PPO, gerÃ§ek Unreal CharacterMovement'i kontrol ediyor.
- [x] KÄ±sa PPO eÄŸitimi yapÄ±ldÄ±; checkpoint kaydedilip yeniden yÃ¼klenerek ayrÄ± deÄŸerlendirmede kullanÄ±ldÄ±. SonuÃ§lar yalnÄ±z kontrollÃ¼ pilot kapsamÄ±ndadÄ±r; genel Ã¶ÄŸrenilmiÅŸ baÅŸarÄ± iddiasÄ± deÄŸildir.
- [ ] GÃ¶rsel model, Unreal ve RL iÃ§in VRAM/CPU/RAM ve simÃ¼lasyon adÄ±m hÄ±zÄ±nÄ± Ã¶lÃ§; gerekiyorsa iÅŸleri sÄ±rayla Ã§alÄ±ÅŸtÄ±r.
- [ ] Hedef teslimde Ã¶rnek aÃ§ma, yÃ¼rÃ¼me ve politika Ã§Ä±karÄ±mÄ±nÄ± kÃ¼Ã§Ã¼k test build/araÃ§ Ã¼zerinde erken dene.

**BittiÄŸinde:** Motorla gerÃ§ek etkileÅŸim, reset ve checkpoint yÃ¼kleme Ã§alÄ±ÅŸmalÄ±; daÄŸÄ±tÄ±m yolu aÃ§Ä±k olmalÄ±. EÄŸitim sÃ¼resi iÃ§in ancak bu Ã¶lÃ§Ã¼mlerden sonra bÃ¼tÃ§e Ã§Ä±karÄ±lmalÄ±.

### AÅŸama 2 â€” Ortak sahne sÃ¶zleÅŸmesi ve Ã¼retim (R-02, R-09)

- [ ] `schema_version`, `scene_revision`, kaynak Ã§izim sÃ¼rÃ¼mÃ¼, koordinat eksenleri, metre Ã¶lÃ§eÄŸi ve seed alanlarÄ±nÄ± tanÄ±mla.
- [ ] Arazi iÃ§in yÃ¼kseklik verisi; nehir/orman iÃ§in poligon; yol iÃ§in merkez Ã§izgisi+geniÅŸlik; ev iÃ§in footprint+yÃ¶n; kÃ¶prÃ¼ iÃ§in uÃ§lar+tabliye+baÄŸlÄ± nehir sakla.
- [ ] KararlÄ± entity kimliÄŸi, asset anahtarÄ±, sahiplik, baÄŸÄ±mlÄ±lÄ±k ve kullanÄ±cÄ± override alanlarÄ±nÄ± tanÄ±mla.
- [ ] Sahne ve nesne dÃ¼zeyinde `description` alanÄ±nÄ± tanÄ±mla. Model aÃ§Ä±klamasÄ±nÄ± kullanÄ±cÄ± metninden ayÄ±r; aÃ§Ä±klama tek baÅŸÄ±na doÄŸrulanmÄ±ÅŸ geometri veya test sonucu sayÄ±lmasÄ±n.
- [ ] `appearance.drawing_color` ve `appearance.drawing_color_hex` ile Ã§izimde gÃ¶zlenen rengi; `surface.material_type` ile istenen malzeme tÃ¼rÃ¼nÃ¼ (Ã¶r. `mud`, `soil`, `wood`) ayrÄ± tut. `brown` renk, `mud` malzeme tÃ¼rÃ¼dÃ¼r. Renkten malzemeye geÃ§iÅŸ sÃ¶zlÃ¼k, kullanÄ±cÄ± notu veya onaylÄ± model Ã¶nerisiyle aÃ§Ä±klansÄ±n.
- [ ] AlanlarÄ±n kaynaÄŸÄ±nÄ± belirt: kullanÄ±cÄ± seÃ§imi, kullanÄ±cÄ± notu, gÃ¶rÃ¼ntÃ¼den Ã¶lÃ§Ã¼m, renk sÃ¶zlÃ¼ÄŸÃ¼ veya model Ã¶nerisi. Bilinmeyen malzemeyi uydurma; boÅŸ/kararsÄ±z durumu kullanÄ±cÄ±ya gÃ¶ster.
- [ ] `original_prompt` iÃ§inde kullanÄ±cÄ±nÄ±n Ã¶zgÃ¼n istemini deÄŸiÅŸtirmeden, Ã§izim revizyonu dÃ¼zeyinde sakla. KullanÄ±cÄ± yalnÄ±z gÃ¶rsel verdiyse bu alan boÅŸ olabilir; kullanÄ±cÄ± adÄ±na istem Ã¼retme. AyrÄ± nesneler bu kayda referans verebilsin.
- [ ] Modele gÃ¶nderilen gerÃ§ek talimatÄ± (`model_prompt`), model kimliÄŸini, Ã¼retim ayarlarÄ±nÄ± ve ham yanÄ±tÄ± da ayrÄ± deney/yorum kaydÄ±nda sakla; bunlarÄ± `original_prompt` ile karÄ±ÅŸtÄ±rma.
- [ ] Ä°zinli malzeme tÃ¼rÃ¼ â†’ katalog anahtarÄ± â†’ gerÃ§ek Unreal materyal referansÄ± eÅŸleme tablosu oluÅŸtur. Ã–rnek: `mud` â†’ katalogdaki Ã§amur materyali. GerÃ§ek materyal ve dosya yolunu uygulama seÃ§sin; model yalnÄ±z izinli anlamsal deÄŸer Ã¶nersin.
- [ ] Bilinmeyen malzeme/katalog anahtarÄ±nÄ± ve modelin dÃ¶ndÃ¼rdÃ¼ÄŸÃ¼ dosya yollarÄ±nÄ± doÄŸrulamada yakala; sessizce rastgele asset kullanma. KullanÄ±cÄ± seÃ§imi veya aÃ§Ä±kÃ§a belirtilen varsayÄ±lan yoluyla Ã§Ã¶z.
- [ ] GeÃ§ersiz referans, poligon, Ã¶lÃ§ek, asset ve sÃ¼rÃ¼mÃ¼ sahneye uygulanmadan reddet.
- [ ] Elle yazÄ±lmÄ±ÅŸ geÃ§erli veriden kÃ¼Ã§Ã¼k dÄ±ÅŸ mekÃ¢nÄ± Unreal'da Ã¼ret; hazÄ±r, kullanÄ±m hakkÄ± olan assetler kullan.
- [ ] Karakter boyutu, Ã§arpÄ±ÅŸma, kÃ¶prÃ¼ giriÅŸ yÃ¼ksekliÄŸi ve zemin geÃ§iÅŸlerini kontrol et.

**BittiÄŸinde:** Elle yazÄ±lmÄ±ÅŸ veriden oynanabilir dÄ±ÅŸ mekÃ¢n oluÅŸmalÄ± ve sahne tekrar aÃ§Ä±labilmeli.

### AÅŸama 3 â€” Ã‡izimden geometri ve anlam Ã§Ä±karÄ±mÄ± (R-01, R-09)

- [ ] Ä°lk sÃ¶zlÃ¼ÄŸÃ¼ tanÄ±mla: arazi/orman/nehir/yol/ev/kÃ¶prÃ¼, baÅŸlangÄ±Ã§ ve hedef, ayrÄ± yÃ¼kseklik notu.
- [ ] Dijital Ã§izimde doÄŸrudan ÅŸekil verisini kullan; PNG/fotoÄŸrafta hizalama, renk ve kontur yolunu ekle.
- [ ] Gemma'nÄ±n etiket/not/iliÅŸki Ã¶nerisini geometriden ayrÄ± kaydet; ÅŸema doÄŸrulamasÄ± yap.
- [ ] GÃ¶rsel deneyin sonraki sÃ¼rÃ¼mÃ¼ne nesne aÃ§Ä±klamasÄ±, gÃ¶zlenen renk ve malzeme Ã¶nerisini ekle. Kahverengi ÅŸekil tek baÅŸÄ±na `mud` kanÄ±tÄ± olmasÄ±n; kullanÄ±cÄ± notu/renk sÃ¶zlÃ¼ÄŸÃ¼yle belirtilen malzeme ile modelin tahminini ayrÄ± deÄŸerlendir.
- [ ] Ã–zgÃ¼n istemin birebir korunduÄŸunu, aÃ§Ä±klama ve renk alanlarÄ±nÄ±n doÄŸrulandÄ±ÄŸÄ±nÄ±, `mud` eÅŸlemesinin gerÃ§ek katalogdan geldiÄŸini ve uydurma dosya yolunun reddedildiÄŸini kontrol et.
- [ ] Serbest model kutularÄ±nÄ± otomatik olarak kesin sÄ±nÄ±r kabul etme; poligon/spline Ã§Ä±karÄ±mÄ± ve dÃ¼zeltme ekranÄ± ekle.
- [ ] FarklÄ± kiÅŸilerden/Ã§izimlerden ayrÄ±lmÄ±ÅŸ geliÅŸtirme ve saklÄ± deÄŸerlendirme girdileri oluÅŸtur. AynÄ± haritanÄ±n revizyonlarÄ±nÄ± baÄŸÄ±msÄ±z Ã¶rnek sayma.
- [ ] Basit CV ile Gemma katkÄ±sÄ±nÄ± aynÄ± girdilerde karÅŸÄ±laÅŸtÄ±r. SÄ±nÄ±r hatasÄ± kalÄ±rsa SAM gibi bir aday modeli Ã¶lÃ§.
- [ ] Ä°nce ayarÄ± yalnÄ±z tekrarlanan Ã¶lÃ§Ã¼lmÃ¼ÅŸ hata ve yeterli etiketli veri varsa deÄŸerlendir; genel gÃ¶rsel modeli sÄ±fÄ±rdan eÄŸitme iÅŸine baÅŸlangÄ±Ã§ta girme.

**BittiÄŸinde:** Desteklenen gerÃ§ek Ã§izim onaylÄ± sÃ¶zleÅŸmeye dÃ¶nÃ¼ÅŸÃ¼p Unreal'da yerleÅŸim korunarak aÃ§Ä±lmalÄ±. Sentetik deney ile gerÃ§ek Ã§izim sonuÃ§larÄ± ayrÄ± raporlanmalÄ±.

### AÅŸama 4 â€” Revizyon, kimlik ve elle dÃ¼zenleme (R-03, R-04)

- [ ] Dijital ÅŸekil ID'lerini koru; raster revizyonda hizalama ve tÃ¼r/konum/ÅŸekil/iliÅŸki eÅŸleÅŸtirmesi yap.
- [ ] DÃ¼ÅŸÃ¼k gÃ¼venli eÅŸleÅŸmeyi kullanÄ±cÄ±ya sor; oda adÄ±/etiket gibi deÄŸiÅŸebilir metinleri kimlik sayma.
- [ ] Ekleme, gÃ¼ncelleme ve silme farkÄ±nÄ± hesapla; nehirâ†’kÃ¶prÃ¼/kÄ±yÄ±/test baÄŸÄ±mlÄ±lÄ±klarÄ±nÄ± geniÅŸlet.
- [ ] Entity/bÃ¶lge bazlÄ± seed kullan; ilgisiz orman parÃ§alarÄ± revizyonda rastgele deÄŸiÅŸmesin.
- [ ] Ãœretilen temel deÄŸerleri kullanÄ±cÄ± override'larÄ±ndan ayÄ±r. AyrÄ± manuel dekor ile Ã¼retilen evin Ã§atÄ±sÄ±ndaki deÄŸiÅŸikliÄŸi ayrÄ± test et.
- [ ] SÃ¼rÃ¼m denetimi, Ã¶nizleme, tek iÅŸlemde uygulama, hata halinde geri dÃ¶nÃ¼ÅŸ ve undo ekle.
- [ ] AynÄ± yamanÄ±n tekrarÄ±, Ã§atÄ± korumasÄ±, silme Ã§atÄ±ÅŸmasÄ± ve iÅŸlem ortasÄ± hata senaryolarÄ±nÄ± doÄŸrula.

**BittiÄŸinde:** Nehir deÄŸiÅŸir, ilgili parÃ§alar yenilenir, ev Ã§atÄ±sÄ± ve ilgisiz nesneler korunur; aynÄ± yama kopya Ã¼retmez.

### AÅŸama 5 â€” RL test oyuncusunu eÄŸit ve Ã¶lÃ§ (R-05, R-06)

- [ ] Ä°lk gÃ¶zlem: hedef yÃ¶nÃ¼/mesafesi, hÄ±z, yere temas, yerel engel ve uÃ§urum sensÃ¶rleri. GÃ¶rÃ¼ntÃ¼den RL'yi ayrÄ± geniÅŸletme olarak tut.
- [ ] Aksiyon: hareket, dÃ¶nÃ¼ÅŸ, zÄ±plama. EÄŸitim ve testte aynÄ± karakter/kapsÃ¼l/hareket parametrelerini kullan.
- [ ] Ã–dÃ¼lÃ¼ hedefe ilerleme+belirlenen geÃ§iÅŸe uyma+ulaÅŸma Ã¼zerinden kur; boÅŸluk, takÄ±lma ve sÃ¼re aÅŸÄ±mÄ±nÄ± kaydet. Ã–dÃ¼l kestirmelerini incele.
- [ ] Ã–nce dÃ¼z hedef, sonra geniÅŸ kÃ¶prÃ¼, ardÄ±ndan dar kÃ¶prÃ¼/eÄŸim/basamak; eÄŸitim parkurlarÄ±nÄ± Ã§eÅŸitlendir.
- [ ] PPO gibi hazÄ±r algoritma uygulamasÄ±yla politikayÄ± eÄŸit. KullanÄ±lÄ±rsa insan gÃ¶sterimi/taklit Ã¶n eÄŸitimini ve RL katkÄ±sÄ±nÄ± ayrÄ± belgele.
- [ ] EÄŸitim ve saklÄ± test parkurlarÄ±nÄ± ayÄ±r; eriÅŸilebilir ve kasÄ±tlÄ± kopuk Ã¶rnekleri ayÄ±r. Kopuk sahneleri yanlÄ±ÅŸlÄ±kla her zaman Ã§Ã¶zÃ¼lebilir eÄŸitim gÃ¶revi sayma.
- [ ] PolitikayÄ± sabitle; yeni Ã§izimlerden Ã¼retilen dÃ¼nyalarda yeniden eÄŸitim olmadan birden fazla deneme yap.
- [ ] AynÄ± parkurlarda NavMesh/basit kontrolcÃ¼ ve RL sonuÃ§larÄ±nÄ± ayrÄ± gÃ¶ster; RL'nin ne kattÄ±ÄŸÄ±nÄ± Ã¶lÃ§.
- [ ] KÃ¶prÃ¼ kontrol noktasÄ± sÄ±rasÄ±nÄ±, yÃ¶rÃ¼ngeyi, baÅŸarÄ±sÄ±zlÄ±k konumunu, politika/sahne sÃ¼rÃ¼mÃ¼nÃ¼ ve baÅŸlangÄ±Ã§ seed'ini kaydet.
- [ ] BaÅŸarÄ± oranÄ±nÄ± Ã¶rnek ve deneme sayÄ±sÄ±yla raporla; ajan baÅŸarÄ±sÄ±zlÄ±ÄŸÄ±nÄ± imkÃ¢nsÄ±zlÄ±k diye etiketleme.

**BittiÄŸinde:** GerÃ§ek Ã¶ÄŸrenilmiÅŸ politika saklÄ± parkurlarda sÄ±nanmÄ±ÅŸ, baÅŸarÄ±sÄ±z geÃ§iÅŸ tekrar oynatÄ±lmÄ±ÅŸ ve dÃ¼zeltme sonrasÄ± karÅŸÄ±laÅŸtÄ±rÄ±labilir test yapÄ±lmÄ±ÅŸ olmalÄ±. BaÅŸarÄ± eÅŸiÄŸi pilot Ã¶lÃ§Ã¼mÃ¼nden sonra kararlaÅŸtÄ±rÄ±lmalÄ±.

### AÅŸama 6 â€” Kiro araÃ§ dÃ¶ngÃ¼sÃ¼ ve kullanÄ±cÄ± deneyimi (R-07)

- [ ] `.kiro/specs/`, steering ve hÄ±zlÄ± doÄŸrulama hook'u oluÅŸtur; gerÃ§ek bir kusurun yakalandÄ±ÄŸÄ± izi sakla.
- [ ] `inspect_world`: gerÃ§ek nesne, sÃ¼rÃ¼m, baÄŸÄ±mlÄ±lÄ±k ve override oku.
- [ ] `apply_scene_patch`: doÄŸrulanmÄ±ÅŸ sÃ¼rÃ¼mlÃ¼ yamayÄ± Ã¶nizle/uygula; sonuÃ§ta etkilenen ve korunan nesneleri bildir.
- [ ] `run_playtest`: gerÃ§ek RL testini baÅŸlat; uzun iÅŸlerde job ID, ilerleme, iptal ve sonuÃ§ sun.
- [ ] Kiro'nun motor raporunu okuyup dÃ¼zeltme Ã¶nermesini gÃ¶ster; modelin yazdÄ±ÄŸÄ± baÅŸarÄ± metnini test sonucu kabul etme.
- [ ] YÃ¼kleâ†’yorum dÃ¼zeltâ†’Ã¼retâ†’oynaâ†’Ã§izimi deÄŸiÅŸtirâ†’RL ile sÄ±naâ†’dÃ¼zelt akÄ±ÅŸÄ±nÄ± tek, anlaÅŸÄ±lÄ±r yÃ¼zeyde tamamla.

**BittiÄŸinde:** CanlÄ± araÃ§ Ã§aÄŸrÄ±sÄ± gerÃ§ek sahne ve gerÃ§ek test sonucu Ã¼zerinde Ã§alÄ±ÅŸmalÄ±; Ã¶zel ACP arayÃ¼zÃ¼ ancak ihtiyaÃ§ varsa eklenmeli.

### AÅŸama 7 â€” UÃ§tan uca kanÄ±t ve teslim (R-08)

- [ ] AynÄ± dÄ±ÅŸ mekÃ¢nÄ±n ilk ve revize Ã§izimini gÃ¶ster; ev Ã§atÄ±sÄ±nÄ± elle deÄŸiÅŸtir.
- [ ] Nehri geniÅŸlet; kÄ±sa kalan kÃ¶prÃ¼de RL denemesini kaydet. Fiziksel sonuca gÃ¶re dÃ¼ÅŸme/atlama/baÅŸarÄ±yÄ± raporla; Ã¶nceden yazÄ±lmÄ±ÅŸ baÅŸarÄ±sÄ±zlÄ±k oynatma.
- [ ] KÃ¶prÃ¼yÃ¼ dÃ¼zelt; aynÄ± koÅŸullarda yeniden sÄ±na ve Ã§atÄ± korumasÄ±nÄ± gÃ¶ster.
- [ ] AlgÄ±lama, Ã¼retim, revizyon ve RL sÃ¼relerini ayrÄ± Ã¶lÃ§; terminalde geÃ§en sÃ¼reyi gÃ¶ster. Bilinmeyen ETA'yÄ± tahmin diye sunma.
- [ ] Temiz Windows ortamÄ±nda eriÅŸim/kurulum, Ã¶rnek aÃ§ma ve politika Ã§Ä±karÄ±mÄ±nÄ± doÄŸrula.
- [ ] README, lisanslar, varlÄ±k/model kaynaklarÄ±, indirme adÄ±mlarÄ±, sÃ¼rÃ¼mler ve bilinen sÄ±nÄ±rlamalarÄ± yaz.
- [ ] Ä°ngilizce Ã¼rÃ¼n aÃ§Ä±klamasÄ±, Kiro kullanÄ±m kanÄ±tÄ± ve Ã¼Ã§ dakikadan kÄ±sa gerÃ§ek uygulama videosunu hazÄ±rla.
- [ ] GitHub, uygulama/test build ve video baÄŸlantÄ±larÄ±nÄ± doÄŸrula; jÃ¼ri eriÅŸimini deÄŸerlendirme sonuna kadar sÃ¼rdÃ¼r.

## 6. DoÄŸrulama

Her aÅŸama iÃ§in girdi, beklenen davranÄ±ÅŸ, gerÃ§ek Ã§Ä±ktÄ± ve tekrar komutu birlikte saklanÄ±r. Ã–nceki aÅŸama baÅŸarÄ±sÄ± sonraki aÅŸama baÅŸarÄ±sÄ± sayÄ±lmaz: kutu Ã§Ä±karÄ±mÄ± geometri Ã¼retimi deÄŸildir; sahne Ã¼retimi RL deÄŸildir; tek eÄŸitim koÅŸusu genelleme deÄŸildir.

## 7. Riskler ve Ã¶nlemler

- Model ÅŸekli yanlÄ±ÅŸ okur â†’ PNG Ã¼zerinde gerÃ§ek/tahmin karÅŸÄ±laÅŸtÄ±rmasÄ±, desteklenen sÃ¶zlÃ¼k ve kullanÄ±cÄ± onayÄ±.
- Kutular sÄ±nÄ±rlarÄ± temsil etmez â†’ poligon/spline Ã§Ä±karÄ±mÄ± ve geometri denetimi.
- GPU belleÄŸi yetmez â†’ model/Unreal/eÄŸitim Ã¶lÃ§Ã¼mÃ¼ ve sÄ±ra ile Ã§alÄ±ÅŸtÄ±rma; kalite Ã¶lÃ§Ã¼lmeden model kÃ¼Ã§Ã¼ltmeyi baÅŸarÄ± sayma.
- EÄŸitim yavaÅŸ veya baÅŸarÄ±sÄ±z â†’ ilk parkurda adÄ±m hÄ±zÄ±/Ã¶ÄŸrenme Ã¶lÃ§Ã¼mÃ¼; gÃ¶zlem/Ã¶dÃ¼l/reset hatasÄ±nÄ± bÃ¼yÃ¼k eÄŸitimden Ã¶nce Ã§Ã¶z.
- Revizyon kullanÄ±cÄ± iÅŸini kaybettirir â†’ temel+override kaydÄ±, Ã§atÄ±ÅŸma ve undo; nesne etiketi tek baÅŸÄ±na yeterli sayÄ±lmaz.
- EditÃ¶r aracÄ± paketlenemez â†’ daÄŸÄ±tÄ±m yolunu AÅŸama 1'de doÄŸrula.

## 8. Åimdiki ilk eylem

`python -u experiments/ollama_sketch/run_probe.py` ile yerel Gemma'nÄ±n Ã¼Ã§ kontrollÃ¼ gÃ¶rÃ¼ntÃ¼deki gerÃ§ek Ã§Ä±ktÄ±sÄ±nÄ± incele. SonuÃ§: `experiments/ollama_sketch/RESULTS.md` ve `artifacts/`.

## PlanÄ±n kÄ±sa eleÅŸtiri ve revizyon kaydÄ± (goal-plan-grill)

**Ä°lk yaklaÅŸÄ±m:** GÃ¶rsel modelâ†’tam dÃ¼nyaâ†’revizyonâ†’en sonda RL. **Ä°lk eleÅŸtiri: FAIL.** RL ve paketleme uyumsuzluÄŸu Ã§ok geÃ§ ortaya Ã§Ä±kÄ±yor; kutu Ã§Ä±karÄ±mÄ± gerÃ§ek sahne gibi algÄ±lanabilir.

**Revizyon:** Yerel gÃ¶rsel deneyin arkasÄ±na erken Unreal/RL/reset/checkpoint/daÄŸÄ±tÄ±m denemesi eklendi; geometri, Ã¶lÃ§ek, kimlik ve gÃ¶rsel kutular ayrÄ±ldÄ±. **Ä°kinci eleÅŸtiri: WEAK PASS.** EÄŸitim baÅŸarÄ±sÄ± ile yeni Ã§izime genelleme ve kullanÄ±cÄ± dÃ¼zenlemelerinin sahipliÄŸi hÃ¢lÃ¢ ayrÄ± kanÄ±t gerektiriyor.

**Son revizyon:** SaklÄ± test parkurlarÄ±, tekrar koÅŸullarÄ±, ayrÄ± dekor/Ã¶zellik override testleri ve aÅŸama bitiÅŸ Ã¶lÃ§Ã¼tleri eklendi. **Son kapÄ±: APPROVED â€” bu bir yÃ¼rÃ¼tme sÄ±rasÄ± onayÄ±dÄ±r; henÃ¼z kurulmamÄ±ÅŸ sistemin baÅŸarÄ± veya sÃ¼re garantisi deÄŸildir.**

Kaynaklar: [yarÄ±ÅŸma kurallarÄ±](https://kiroween.devpost.com/rules), [Ollama chat API](https://docs.ollama.com/api/chat), [Learning Agents](https://dev.epicgames.com/documentation/en-us/unreal-engine/API/PluginIndex/LearningAgents), [Schola](https://gpuopen.com/amd-schola/). Odaâ€“kapÄ± raporundaki kapsam bu plana aktarÄ±lmadÄ±.

## KÄ±rmÄ±zÄ± rota / gerÃ§ek Unreal RL pilotu â€” 12 KasÄ±m 2026

- [x] KontrollÃ¼ kÄ±rmÄ±zÄ± Ã§izgi renk segmentasyonuyla Ã§Ä±karÄ±ldÄ±; aÃ§Ä±k 100 Ã— 75 metre Ã¶lÃ§eÄŸiyle sÄ±ralÄ± rota noktalarÄ±na dÃ¶nÃ¼ÅŸtÃ¼rÃ¼ldÃ¼. Dallanma/kopuk Ã§izgi reddi dahil 5 test geÃ§ti. GerÃ§ek kullanÄ±cÄ± Ã§izimi henÃ¼z sÄ±nanmadÄ±.
- [x] Yerel TCP Ã¼zerinden Gymnasium â†’ gerÃ§ek Unreal CharacterMovement â†’ gÃ¶zlem â†’ reset dÃ¶ngÃ¼sÃ¼ kuruldu. Aksiyon baÅŸÄ±na tam 4 fizik karesi kontrol ediliyor; betik kontrolcÃ¼sÃ¼ RL diye sunulmuyor.
- [x] PPO politikasÄ± 65.536 aksiyonda 143,186 saniyede eÄŸitildi (457,7 aksiyon/s). Checkpoint yeniden yÃ¼klenerek ayrÄ± denemelerde kullanÄ±ldÄ±.
- [x] EÄŸitilmiÅŸ politika: normal kÃ¶prÃ¼ 10/10, dar kÃ¶prÃ¼ 10/10, yeni rota 10/10; kopuk kÃ¶prÃ¼ 0/10 ve 10 fiziksel dÃ¼ÅŸme. Tek eÄŸitim tohumu ve sÄ±nÄ±rlÄ± sahne ailesi; genel baÅŸarÄ±/geÃ§ilmezlik iddiasÄ± yok.
- [x] Rastgele ve eÄŸitimsiz politika 0/10; basit rota kontrolcÃ¼sÃ¼ 10/10. Basit kontrolcÃ¼ Ã§izgiyi daha doÄŸru izledi: ortalama 0,031 m, PPO 0,462 m. Bu gÃ¶revde RL Ã¼stÃ¼nlÃ¼ÄŸÃ¼ gÃ¶sterilmedi.
- [x] 70 deÄŸerlendirme bÃ¶lÃ¼mÃ¼ / 9.615 durum kaydÄ±, eÄŸitim eÄŸrisi, gerÃ§ekleÅŸen yollar ve HTML tekrar oynatÄ±mÄ± kaydedildi. BeÅŸ PNG incelendi; baÄŸlÄ± tarayÄ±cÄ± bulunmadÄ±ÄŸÄ±ndan gerÃ§ek tarayÄ±cÄ± gÃ¶rÃ¼nÃ¼mÃ¼ doÄŸrulanmadÄ±.
- [x] Dengeli/gÃ¼venli/hÄ±zlÄ± Ã¶dÃ¼l profilleri yapÄ±landÄ±rÄ±ldÄ±; yalnÄ±z dengeli profil eÄŸitildi. Profil deÄŸiÅŸimi yeni eÄŸitim gerektiriyor.
- [ ] KullanÄ±cÄ±nÄ±n rota Ã§izmesi/dÃ¼zeltmesi ve Ã¶dÃ¼l profili seÃ§mesi iÃ§in gerÃ§ek arayÃ¼z ekle; Ã§izgi onayÄ±nÄ± eÄŸitimden ayÄ±r.
- [ ] DÃ¶nÃ¼ÅŸ/zÄ±plama, yerel engel algÄ±sÄ±, farklÄ± dÃ¼nyalar, Ã§oklu eÄŸitim tohumlarÄ±, baÅŸarÄ±sÄ±zlÄ±k teÅŸhisi ve eÄŸitim iptali desteÄŸini geniÅŸlet.
- [ ] FarklÄ± zorluklarda basit kontrolcÃ¼ ile RL'yi karÅŸÄ±laÅŸtÄ±r; RL'nin ek deÄŸerini Ã¶lÃ§. PaketlenmiÅŸ uygulama ve canlÄ± 3D izleme henÃ¼z doÄŸrulanmadÄ±.

Rapor: [KÄ±rmÄ±zÄ± rota RL HTML](../experiments/rl_path/RESULTS.html). Tekrar: [RL pilot README](../experiments/rl_path/README.md).

## Rota Ã¼zerinde engel deneyi â€” 12 KasÄ±m 2026

- [x] AynÄ± PPO checkpoint'i deÄŸiÅŸtirilmeden; aynÄ± kÄ±rmÄ±zÄ± rota ve eÅŸleÅŸtirilmiÅŸ baÅŸlangÄ±Ã§larla Ã¼Ã§ sahnede 90 deneme Ã§alÄ±ÅŸtÄ±rÄ±ldÄ±.
- [x] Engel rota dÄ±ÅŸÄ±nda: PPO 10/10, basit rota kontrolcÃ¼sÃ¼ 10/10. Rota Ã¼zerindeki 2 m geniÅŸ engel: PPO 10/10, basit kontrolcÃ¼ 0/10. Engel 4 m geniÅŸletilince ikisi de 0/10.
- [x] Engel geometrisini bilen, elle yazÄ±lmÄ±ÅŸ detour kontrolÃ¼ her iki engelde 10/10 tamamladÄ±; Ã¶zgÃ¼n sÄ±ralÄ± kontrol noktalarÄ± deÄŸiÅŸtirilmedi. Bu kontrol adil bir RL rakibi deÄŸil, fiziksel geÃ§iÅŸ olanaÄŸÄ±nÄ±n doÄŸrulamasÄ±dÄ±r.
- [x] KÃ¼Ã§Ã¼k engelde PPO'nun X hareketinin durup Y hareketinin devam ettiÄŸi, yan yÃ¼z boyunca kayarak geÃ§tiÄŸi kaydedildi. Genel engel algÄ±sÄ±/kaÃ§Ä±nma Ã¶ÄŸrenildiÄŸi iddia edilmedi; politika engelli sahnede eÄŸitilmedi.
- [x] 13.982 durum kaydÄ±, gerÃ§ek engel Ä±ÅŸÄ±n kimliÄŸi/mesafesi, gerÃ§ek kÃ¶prÃ¼ zemin kimliÄŸi ve Ã¶lÃ§Ã¼len simÃ¼lasyon zamanÄ± doÄŸrulandÄ±. Model hash'i deÄŸiÅŸmedi. Deney aÃ§Ä±lÄ±ÅŸ/kapanÄ±ÅŸ dahil 36,095 s, derleme ayrÄ±ca 7,99 s sÃ¼rdÃ¼.
- [x] ÃœÃ§ Unreal otomasyon testi ve beÅŸ rota testi geÃ§ti. [HTML rapor](../experiments/rl_obstacle/RESULTS.html) ve Ã¼Ã§ PNG hazÄ±rlandÄ±.
- [ ] Sonraki deneyde yatay engel sensÃ¶rlerini politika gÃ¶zlemine ekle; deÄŸiÅŸken engellerle eÄŸitim ve eÄŸitimde gÃ¶rÃ¼lmeyen konum/geniÅŸliklerde test yap. AynÄ± bilgiye eriÅŸen gerÃ§ek bir kaÃ§Ä±nma kontrolcÃ¼sÃ¼yle karÅŸÄ±laÅŸtÄ±r; dondurulmuÅŸ politikanÄ±n bu Ã¶lÃ§Ã¼mlerini koru.

## Yatay sensÃ¶r + deÄŸiÅŸken engel eÄŸitimi â€” 12 KasÄ±m 2026

- [x] GerÃ§ek Unreal karakterine 16 yÃ¶nde 6 m menzilli yatay Ä±ÅŸÄ±n sensÃ¶rÃ¼ eklendi; politika girdisi 15 â†’ 31 oldu. Eski politika dosyasÄ± korundu; yeni baÄŸlantÄ±lar baÅŸlangÄ±Ã§ta sÄ±fÄ±rdÄ± ve baÅŸlangÄ±Ã§ aksiyonlarÄ± eski modelle tam eÅŸleÅŸti.
- [x] DeÄŸiÅŸken konum/geniÅŸlik/derinlik/Y kaymasÄ± iÃ§eren engellerle 131.072 ek PPO aksiyonu, 308,534 s iÃ§inde eÄŸitildi. 1.342 eÄŸitim bÃ¶lÃ¼mÃ¼ tamamlandÄ±; tek eÄŸitim tohumu 19.
- [x] EÄŸitim Ã¶ncesinde kilitlenen beÅŸ yeni engel durumu ve rota dÄ±ÅŸÄ± kontrol Ã¼zerinde toplam 240 deneme Ã§alÄ±ÅŸtÄ±rÄ±ldÄ± (120,936 s). EÄŸitim sonrasÄ±nda saklÄ± sonuca gÃ¶re ek eÄŸitim/model seÃ§imi yapÄ±lmadÄ±.
- [x] Kontrol hariÃ§: eski PPO 0/50, yeni sensÃ¶rlÃ¼ PPO 20/50, aynÄ± yeni model kÃ¶r sensÃ¶rlerle 10/50, aynÄ± sensÃ¶r bilgisine eriÅŸen basit kontrolcÃ¼ 50/50. Yeni konum ve Ã¼st Y kaymasÄ± geÃ§ildi; geniÅŸlik, birleÅŸik boyut/konum ve alt Y kaymasÄ± baÅŸarÄ±sÄ±z. Genel RL Ã¼stÃ¼nlÃ¼ÄŸÃ¼ iddia edilmiyor.
- [x] 240 denemede eÅŸleÅŸtirilmiÅŸ baÅŸlangÄ±Ã§lar, Ã¶zgÃ¼n sÄ±ralÄ± rota hedefleri, gerÃ§ek kÃ¶prÃ¼ zemin temasÄ±, fizik kareleri ve Ã¶lÃ§Ã¼len zaman doÄŸrulandÄ±. Motor sensÃ¶rleri baÄŸÄ±msÄ±z Ä±ÅŸÄ±n/kutu kesiÅŸimiyle karÅŸÄ±laÅŸtÄ±rÄ±ldÄ±; en bÃ¼yÃ¼k fark yaklaÅŸÄ±k 0,00000461 m.
- [x] DÃ¶rt sensÃ¶r testi, beÅŸ rota testi ve Ã¼Ã§ mevcut Unreal otomasyon testi geÃ§ti. [HTML rapor](../experiments/rl_sensor/RESULTS.html), sensÃ¶r taramasÄ±, eÄŸitim/test daÄŸÄ±lÄ±mÄ± ve gerÃ§ekleÅŸen yollarÄ±n PNG'leri kaydedildi.
- [ ] Genel engelden kaÃ§Ä±nma baÅŸarÄ±sÄ± iÃ§in daha Ã§eÅŸitli eÄŸitim ve geÃ§ici rota sapmasÄ± davranÄ±ÅŸÄ±nÄ± incele. Bu koÅŸunun testleri artÄ±k gÃ¶rÃ¼lmÃ¼ÅŸ olduÄŸundan sonraki iterasyonda yeni, Ã¶nceden kilitlenen bir saklÄ± kÃ¼me oluÅŸtur; bu sonuÃ§larÄ± karÅŸÄ±laÅŸtÄ±rma olarak koru.

KullanÄ±cÄ±nÄ±n kendi rotasÄ±nÄ± Ã§izmesi, istenen yolun sÄ±ralÄ± hedefler olarak verilmesiyle uyumlu. Bu turda fikir sorusuna yanÄ±t verildi; yeni Ã§izim arayÃ¼zÃ¼ eklenmedi.

## KullanÄ±cÄ±nÄ±n Ã§izdiÄŸi rotayÄ± arayÃ¼ze baÄŸlama â€” 12 KasÄ±m 2026

- [x] AyrÄ± `apps/route_lab/` yerel uygulamasÄ± eklendi. Kalemin sÄ±ralÄ± noktalarÄ± doÄŸrudan metreye Ã§evriliyor; geri dÃ¶nÃ¼ÅŸ ve dÃ¶ngÃ¼ler iÃ§in gÃ¶rÃ¼ntÃ¼ modelinin koordinat tahminine ihtiyaÃ§ yok.
- [x] Ã‡iz â†’ Ã¶nizle â†’ onayla â†’ gerÃ§ek Unreal testi â†’ hareketi oynat akÄ±ÅŸÄ± baÄŸlandÄ±. BaÅŸlangÄ±Ã§ tam kullanÄ±cÄ± noktasÄ±na konuyor; Ã¶nizlemedeki kontrol noktalarÄ± aynÄ± sÄ±rayla kullanÄ±lÄ±yor.
- [x] Mevcut PPO, sensÃ¶rlÃ¼ kontrolcÃ¼ ve ikisini karÅŸÄ±laÅŸtÄ±rma seÃ§enekleri eklendi. EÄŸitim veya model dosyasÄ±na yazma yapÄ±lmÄ±yor.
- [x] Ä°ptal, aynÄ± anda tek test, sayfa yenilenince teste/sonuca dÃ¶nme, canlÄ± terminal, sÃ¼re/ilerleme, JSON iÃ§e/dÄ±ÅŸa aktarÄ±mÄ± ve HTML/PNG sonuÃ§larÄ± eklendi. Her koÅŸu ayrÄ± kimlikle saklanÄ±yor.
- [x] GerÃ§ek Chromium fare girdisiyle ileri ve ters iki Ã§izim sÄ±nandÄ±. Ä°leri rotada iki oyuncu baÅŸarÄ±lÄ±; ters rotada PPO sÃ¼re aÅŸÄ±mÄ±, kontrolcÃ¼ baÅŸarÄ±lÄ±. BaÅŸarÄ±sÄ±zlÄ±k kullanÄ±cÄ±ya aÃ§Ä±kÃ§a gÃ¶steriliyor.
- [x] MasaÃ¼stÃ¼/mobil gÃ¶rÃ¼ntÃ¼, oynatÄ±m, iptal, bozuk dosya ve geciken Ã¶nizleme sÄ±nandÄ±; JavaScript hatasÄ± yok. Sekiz uygulama, dÃ¶rt sensÃ¶r, beÅŸ rota ve Ã¼Ã§ Unreal otomasyon testi geÃ§ti.
- [x] Ã–nceden var olan 168 deney/kaynak/veri/model dosyasÄ± hash ile karÅŸÄ±laÅŸtÄ±rÄ±ldÄ±; deÄŸiÅŸiklik yok. Ä°lk HTML belgeleri de deÄŸiÅŸtirilmedi.
- [ ] Genel dÃ¼nya boyutu/sahne seÃ§imi ve canlÄ± 3D viewport desteÄŸini daha sonra geniÅŸlet. Bu arayÃ¼z mevcut 100 Ã— 75 m sahnede Ã§alÄ±ÅŸÄ±r; Ã¶nceki Ã¶lÃ§ek deneyleri kendi akÄ±ÅŸlarÄ±nda korunur.

KullanÄ±m: [Rota AtÃ¶lyesi](../apps/route_lab/README.md). GÃ¶rsel doÄŸrulama: [HTML rapor](../apps/route_lab/VALIDATION.html).

## KÃ¢ÄŸÄ±t fotoÄŸrafÄ±ndan kÄ±rmÄ±zÄ± rota â€” 13 KasÄ±m 2026

- [x] Rota AtÃ¶lyesi'ne gerÃ§ek JPG/PNG/WebP dosya yÃ¼kleme baÄŸlandÄ±; EXIF yÃ¶nÃ¼ dÃ¼zeltiliyor. Harita Ã§erÃ§evesi otomatik bulunuyor veya dÃ¶rt kÃ¶ÅŸe kullanÄ±cÄ± tarafÄ±ndan seÃ§iliyor. Rastgele kÃ¢ÄŸÄ±t/rota bbox'Ä± dÃ¼nya sÄ±nÄ±rÄ± sayÄ±lmÄ±yor.
- [x] Hizalama â†’ kÄ±rmÄ±zÄ± maske â†’ Ã§izgi iskeleti â†’ sÄ±ralÄ± koordinatlar â†’ mevcut Ã¶nizleme/Unreal testi zinciri eklendi. Kesin koordinatlar CV ile Ã§Ä±karÄ±lÄ±yor; LLM Ã§Ä±ktÄ±sÄ± diye sunulmuyor. YÃ¶n tahmin edilmiyor; soldaki uÃ§ A seÃ§ilip kullanÄ±cÄ±ya ters Ã§evirme sunuluyor.
- [x] BeÅŸ kontrollÃ¼ Ã§izim sÄ±nandÄ±: dÃ¼z, kÄ±rÄ±k, sola geri dÃ¶nen, yumuÅŸak eÄŸri ve perspektif/gÃ¶lge/gÃ¼rÃ¼ltÃ¼ Ã¶rneÄŸi. Ortalama hatalar 0,545 / 0,272 / 0,071 / 0,631 / 0,916 piksel; son koÅŸuda Ã§Ä±karÄ±m 0,14â€“0,28 s. Ä°ki ayrÄ± kÄ±rmÄ±zÄ± Ã§izgi ve dallanma reddedildi; kapalÄ± halka da birim testinde reddediliyor.
- [x] Gemma4:12b ayrÄ±ca iki hizalanmÄ±ÅŸ Ã¶rnekte denendi. Yolun genel ÅŸeklini buldu; ortalama hatalar 16,24 / 35,31 piksel oldu. Model Ã§aÄŸrÄ±larÄ± 26,70 s (25,19 s yÃ¼kleme dahil) ve 1,03 s sÃ¼rdÃ¼; sonunda model bellekten boÅŸaltÄ±ldÄ±.
- [x] GerÃ§ek Chromium fotoÄŸraf yÃ¼klemesiyle Ã§Ä±karÄ±lan dÃ¶rt nokta yeniden Ã§izilmeden gerÃ§ek Unreal'a gÃ¶nderildi. PPO ve kontrolcÃ¼ kÃ¶prÃ¼yÃ¼ tamamladÄ±; ilk nokta [222,310] piksel â†’ [22,2;31,0] metre. Rota uzunluÄŸu baÄŸÄ±msÄ±z olarak 52,69 m doÄŸrulandÄ±.
- [x] FotoÄŸraf kaynak hash'i ve nokta hash'i rota JSON'una baÄŸlandÄ±; her Ã§Ä±karÄ±m ayrÄ± ve deÄŸiÅŸmez klasÃ¶rde tutuluyor. Yeni kÄ±rpma eski testin fotoÄŸrafÄ±nÄ± deÄŸiÅŸtirmiyor. Dosya yÃ¼kleme/yÃ¶n Ã§evirme/mobil gÃ¶rÃ¼nÃ¼m/yenileme/manuel kÃ¶ÅŸe ve belirsizlik durumlarÄ± sÄ±nandÄ±.
- [x] DoÄŸrulamada gÃ¶rÃ¼len rota uzunluÄŸu deÄŸiÅŸken Ã§akÄ±ÅŸmasÄ± ve Windows durum dosyasÄ± paylaÅŸÄ±m hatasÄ± dÃ¼zeltildi; regresyon testleri eklendi. FotoÄŸraf akÄ±ÅŸÄ± ve eski Ã§izim arayÃ¼zÃ¼ yeniden geÃ§ti. 14 uygulama ve mevcut 9 Python testi geÃ§ti; Ã¶nceki 156 deney/kaynak/model dosyasÄ± hash ile deÄŸiÅŸmeden doÄŸrulandÄ±.
- [ ] GerÃ§ek insan Ã§izimleri ve telefon kamera fotoÄŸraflarÄ±yla ayrÄ± bir veri kÃ¼mesinde Ã¶lÃ§. Bu testte Ã¼retilen gÃ¶lge/perspektif Ã¶rneÄŸi gerÃ§ek kamera gÃ¶rÃ¼ntÃ¼sÃ¼ deÄŸildir.
- [ ] FotoÄŸraf dÃ¼nya nesneleri/Ã¶lÃ§Ã¼ OCR akÄ±ÅŸÄ±nÄ± mevcut rota arayÃ¼zÃ¼ne ayrÄ±ca baÄŸla. Åu an fotoÄŸraftan yalnÄ±z rota Ã§Ä±karÄ±lÄ±yor ve mevcut 100 Ã— 75 m test dÃ¼nyasÄ±na eÅŸleniyor; telefon iÃ§in LAN/uzak sunucu eriÅŸimi aÃ§Ä±lmadÄ±.

[FotoÄŸraf rotasÄ± HTML raporu](../experiments/photo_path/RESULTS.html).

## BirleÅŸik Ã§izim deneyi ve yarÄ±n devam â€” 13 KasÄ±m 2026

- [x] Tek imagegen gÃ¶rselinde nesneler, kÄ±rmÄ±zÄ± rota ve 50 Ã— 30 m Ã¶lÃ§Ã¼sÃ¼ birlikte Gemma4:12b'ye verildi. Tek ham JSON'da beÅŸ nesne tÃ¼rÃ¼, Ã¶lÃ§Ã¼ ve 12 rota noktasÄ± dÃ¶ndÃ¼. CV rotasÄ± 29 nokta / 55,50 m. Model rotasÄ± ile CV arasÄ±ndaki ortalama uzaklÄ±k 1,45 m; yol kutusu hatalÄ±. Kutular ve rota noktalarÄ± elle dÃ¼zeltilmedi.
- [x] Girdi, ham kutular, yaklaÅŸÄ±k referanslar, metre dÃ¼zlemi, Ã¶lÃ§Ã¼ tablosu, ham/birleÅŸik JSON, prompt ve sÃ¼releri iÃ§eren [HTML rapor](../experiments/combined_scene_route/RESULTS.html) hazÄ±rlandÄ±. 22 doÄŸrulama geÃ§ti; Ollama modeli bellekten boÅŸaltÄ±ldÄ±.
- [x] SÄ±nÄ±rlamalar kaydedildi: otomatik Ã§erÃ§eve bulma baÅŸarÄ±sÄ±z olduÄŸundan kÃ¶ÅŸeler elle iÅŸaretlendi; kahverengi parÃ§alarÄ± ayÄ±rmak iÃ§in deneyde kÄ±rmÄ±zÄ± filtresi daraltÄ±ldÄ±. Mevcut uygulama kodu deÄŸiÅŸmedi. Bu tur yalnÄ±z 2D Ã§Ä±karÄ±m; Unreal/RL Ã§alÄ±ÅŸtÄ±rÄ±lmadÄ±.
- [ ] **KullanÄ±cÄ± kararÄ±: SAM 2 yerine SAM 3.1 yerelde indirilip denenecek.** Bu tur indirme/kurulum/Ã§Ä±karÄ±m yapÄ±lmadÄ±. Devamda Ã¶nce resmi model adÄ±, checkpoint, lisans ve yerel donanÄ±m gereksinimleri doÄŸrulanacak; farklÄ± modele sessizce geÃ§ilmeyecek.
- [ ] SAM 3.1 ile nesne maskelerini Ã§Ä±karÄ±p mevcut Gemma kutularÄ±yla aynÄ± gÃ¶rselde karÅŸÄ±laÅŸtÄ±r. Maskelerden ev/kÃ¶prÃ¼ iÃ§in aÃ§Ä± ve boyut, orman iÃ§in Ã§okgen, nehir/yol iÃ§in kÄ±vrÄ±mlÄ± sÄ±nÄ±r Ã§Ä±karÄ±mÄ±nÄ± deÄŸerlendir. KÄ±rmÄ±zÄ± rota ve nesneler aynÄ± koordinat dÃ¼zleminde tek JSON'da korunacak.
- [ ] Mevcut gÃ¶rsel ve eÄŸik kÃ¶prÃ¼/kÄ±vrÄ±mlÄ± yol iÃ§eren ikinci Ã¶rnekte ÅŸekil, konum, aÃ§Ä± ve sÃ¼releri Ã¶lÃ§; gerÃ§ek telefon fotoÄŸrafÄ± baÅŸarÄ±sÄ± olarak sunma. SAM 3.1'in bu Ã§izimlerde baÅŸarÄ±sÄ± henÃ¼z bilinmiyor.

## Kiro Ã§alÄ±ÅŸma dÃ¼zeni ve SAM 3.1 kurulumu â€” 18 KasÄ±m 2026

- [x] `.kiro/steering/` (product, tech, structure, evidence-rules, scene-contract), `.kiro/hooks/` (sahne sÃ¶zleÅŸmesi, hÄ±zlÄ± Python testleri, tur sonu kanÄ±t kontrolÃ¼) ve `scripts/kiro_checks.py` eklendi. 12 sahne ve 35 Python testi geÃ§ti.
- [x] `.kiro/specs/` altÄ±nda spec'ler: `scene-to-unreal`, `drawing-interpretation`, `rl-playtest`, `route-lab`, `sam31-segmentation`, `kiro-world-tools` (MCP). Gereksinim kimlikleri R-01â€¦R-11 ile baÄŸlÄ±.
- [x] SAM 3.1 resmi kodu ve Python 3.12 + torch 2.10.0 cu128 ortamÄ± `D:\sketchworld_models\` altÄ±na kuruldu; GPU'da import ve CUDA doÄŸrulandÄ±. Checkpoint (`facebook/sam3.1`, gated) henÃ¼z indirilmedi: Hugging Face eriÅŸim onayÄ± ve geÃ§erli token gerekiyor.
- [x] `apps/world_mcp/` MCP sunucusu: `inspect_world`, `apply_scene_patch` (Ã¶nizleme/uygula, beklenen revizyon, sÃ¶zleÅŸme doÄŸrulamasÄ±, tekrar gÃ¼venliÄŸi, elle dÃ¼zenleme Ã§atÄ±ÅŸmasÄ±), `record_manual_edit`, `revert_world`, `run_playtest`/`get_playtest`/`cancel_playtest`. 14 test geÃ§ti.
- [x] Unreal `SketchRLComponent` artÄ±k doÄŸrulanmÄ±ÅŸ sahne JSON'unu doÄŸrudan alabiliyor (aynÄ± parser). Derleme ve 3 Unreal otomasyon testi geÃ§ti.
- [x] Betikli MCP istemcisiyle gerÃ§ek Unreal dÃ¶ngÃ¼sÃ¼: temel sahnede iki kontrolcÃ¼ kÃ¶prÃ¼den geÃ§ti; nehir 12 â†’ 22 m olunca ikisi de x â‰ˆ 40,7 m'de dÃ¼ÅŸtÃ¼; kÃ¶prÃ¼ 18 â†’ 28 m olunca ikisi de geÃ§ti. Evin elle deÄŸiÅŸen malzemesi korundu. Her sahnede kontrolcÃ¼ baÅŸÄ±na tek koÅŸu; toplam 81,3 s. [Rapor](../experiments/mcp_bridge_loop/RESULTS.html)
- [ ] AynÄ± dÃ¶ngÃ¼yÃ¼ Kiro agent'Ä± MCP Ã¼zerinden yÃ¼rÃ¼tsÃ¼n ve oturum kaydedilsin (Ã¶nce `.kiro/settings/mcp.json` kullanÄ±cÄ± tarafÄ±ndan eklenmeli).
- [x] Ã‡izimden dÃ¼nya: ÅŸema v2 (orman, yol, yÃ¶n aÃ§Ä±sÄ±), Unreal'da aÄŸaÃ§/yol Ã¼retimi, CV Ã§Ä±karÄ±cÄ± (`apps/sketch_to_world/`), 5 birim testi. BirleÅŸik Ã§izim â†’ 6 nesne + 29 noktalÄ± rota â†’ MCP dÃ¼nyasÄ± â†’ gerÃ§ek Unreal: PPO ve referans kontrolcÃ¼ kÃ¶prÃ¼den geÃ§ti. GerÃ§ek Unreal gÃ¶rÃ¼ntÃ¼sÃ¼ alÄ±ndÄ±. [README](../experiments/drawing_to_world/README.md)
- [x] Kiro agent'Ä± MCP araÃ§larÄ±nÄ± sohbetten kullandÄ±: nehir geniÅŸletme â†’ dÃ¼ÅŸme â†’ kÃ¶prÃ¼ uzatma â†’ geÃ§iÅŸ; elle dÃ¼zenleme korundu.
- [ ] Perspektif kamera + `capture_view` MCP aracÄ±; kÄ±vrÄ±mlÄ± nehir/orman Ã§okgeni; ikinci Ã§izimden revizyon; SAM 3.1 karÅŸÄ±laÅŸtÄ±rmasÄ±; gerÃ§ek el Ã§izimi seti.

Devam noktasÄ±: `experiments/combined_scene_route/README.md`; mevcut ham yanÄ±tÄ± yeniden model Ã§alÄ±ÅŸtÄ±rmadan incelemek iÃ§in `python -u experiments/combined_scene_route/probe.py --analyze-only`.

- [x] Gemma doÄŸruluÄŸu Ã¶lÃ§Ã¼ldÃ¼ (Ã§izim 2, tek koÅŸu): eski prompt IoU 0,53 â†’ Ä±zgara+yapÄ±landÄ±rÄ±lmÄ±ÅŸ 0,67; CV 0,83; **hibrit SAM 3.1 â†’ Gemma denetimi â†’ SAM kutu sorgusu 0,95**. Ã‡izilen aÄŸaÃ§lar artÄ±k Ã§izildiÄŸi yerde. [Rapor](../experiments/report_drawing_2/RAPOR.html)

- [x] RL rastgele Ã§izim dÃ¼nyalarÄ± (experiments/rl_worlds): 131.072 adÄ±m/312,8 s; kilitli 33 dÃ¼nyada Ã¼Ã§ kontrolcÃ¼ de aynÄ± (25/25 Ã§Ã¶zÃ¼lebilir, 3/3 Ã§izim, kÄ±sa kÃ¶prÃ¼de 2 baÅŸarÄ±/3 dÃ¼ÅŸme) â€” tavan etkisi. SÄ±radaki: zÄ±plama aksiyonu ve boÅŸluk dÃ¼nyalarÄ±, yeni kilitli test seti.

- [x] ZÄ±plama aksiyonu + boÅŸluklu kÃ¶prÃ¼ dÃ¼nyalarÄ±. Kilitli 30 dÃ¼nya: yÃ¼rÃ¼yen PPO boÅŸlukta 3/15, gÃ¶sterimsiz PPO 5/15 (hiÃ§ zÄ±plamadÄ±), taklit (BC) ve BC+PPO 15/15, elle yazÄ±lmÄ±ÅŸ zÄ±playan referans 15/15; geniÅŸ boÅŸlukta herkes 0/5. Property-based testler (4 Ã¶zellik Ã— 60 Ã¶rnek) eklendi.

- [x] RL videosu (R-09, experiments/rl_video): gerÃ§ek Unreal'da render aÃ§Ä±k, karakteri takip eden kamera. AynÄ± donmuÅŸ PPO ve 1/30 s fizik adÄ±mÄ±. Ã‡izim 3 baÅŸarÄ± (14,93 s), drawing_rev_b r2 geniÅŸ nehir dÃ¼ÅŸme (3,73 s), r3 uzatÄ±lmÄ±ÅŸ kÃ¶prÃ¼ baÅŸarÄ± (10,0 s); her biri tek koÅŸu, seed 0, sonuÃ§lar headless playtest ile aynÄ±. SÄ±nÄ±r: render aÃ§Ä±kken UE 5.8.4 6 koÅŸunun 2'sinde RenderGraph assertion ile Ã§Ã¶ktÃ¼ (nedeni bilinmiyor); kayÄ±t aracÄ± aynÄ± koÅŸuyu tekrarlÄ±yor ve Ã§Ã¶kmeyi record.json'a yazÄ±yor.
- [x] FotoÄŸraf girdisi: iÃ§ harita Ã§erÃ§evesi bulunuyor ve dÃ¼zeltiliyor. Ã‡it maskesinden renkli pikseller (Ã§atÄ± kenarÄ±) atÄ±lÄ±yor, Ã§it kesik Ã§izgi boyunca gri Ã§izgi parÃ§alarÄ±yla bÃ¼yÃ¼tÃ¼lÃ¼yor; L biÃ§imli Ã§it tek Ã§oklu Ã§izgi (3 nokta), yolun bÃ¶ldÃ¼ÄŸÃ¼ parÃ§alar birleÅŸiyor. Sentetik fotoÄŸrafta: ev 9,76 Ã— 11,04 m (fixture 10,0 Ã— 11,12), tek L Ã§it; eski koÅŸuda Ã§atÄ±da sahte Ã§it vardÄ± ve alt Ã§it 1,1 m'ydi. Tek koÅŸu; gerÃ§ek telefon fotoÄŸrafÄ± deÄŸil.
