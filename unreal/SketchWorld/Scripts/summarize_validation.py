"""Summarize existing Unreal evidence; does not launch or simulate the engine."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[1]
out = root / 'Validation'
automation = json.loads((out/'Automation/index.json').read_text(encoding='utf-8-sig'))
walk = json.loads((out/'walk_probe.json').read_text(encoding='utf-8-sig'))
fig, axes = plt.subplots(1,2,figsize=(14,6))
for ax, file, title in zip(axes,['baseline_unreal.png','revision_unreal.png'],['Unreal r1 — bridge 18 m','Unreal r2 — same bridge, 24 m']):
    ax.imshow(plt.imread(out/file));ax.set_title(title);ax.axis('off')
fig.suptitle('Actual Unreal runtime captures — JSON-driven blockout')
fig.tight_layout();fig.savefig(out/'revision_comparison.png',dpi=160);plt.close(fig)

samples = walk['samples']
fig, axes = plt.subplots(2,1,figsize=(10,6),sharex=True)
t=[s['elapsed_s'] for s in samples]
axes[0].plot(t,[s['position_cm'][0]/100 for s in samples],marker='o',markersize=3)
axes[0].axhspan(44,56,color='#63c6e8',alpha=.25,label='River X interval (bridge crossing)')
axes[0].set_ylabel('Character X (meters)');axes[0].legend(loc='upper left')
axes[1].plot(t,[s['position_cm'][2]/100 for s in samples],marker='o',markersize=3,label='Capsule center Z')
axes[1].set_ylim(0,2);axes[1].set_ylabel('Character Z (meters)');axes[1].set_xlabel('Elapsed game seconds (includes 2 s preparation)')
axes[1].legend()
for ax in axes:ax.grid(alpha=.25)
fig.suptitle('Real CharacterMovement walk — scripted input, not RL')
fig.tight_layout();fig.savefig(out/'walk_trace.png',dpi=160);plt.close(fig)

rows=['# İlk C++ MVP doğrulaması','',
      'Motor: yerel kurulumdan doğrulanmış Unreal 5.8.4. Windows Editor Development derlemesi başarılı.',
      'Alan: elle seçilmiş 100 × 75 metre; dört elle tanımlanmış entity. Model çıkarımı veya RL bu koşuya bağlı değil.','',
      '## Otomatik testler','', '| Test | Durum | Uyarı | Hata |','|---|---|---:|---:|']
for test in automation['tests']:
    rows.append(f"| {test['fullTestPath']} | {test['state']} | {test['warnings']} | {test['errors']} |")
rows += ['', 'Uyarı, kasıtlı geçersiz materyal girdisinin reddedilmesiyle üretilen beklenen uygulama kaydıdır. Testlerin güncel durumları yukarıdaki tabloda yer alır.', '',
         'TwoDrawingsAndMeters, 50 × 30 metre ölçü notlu iki çizimden gelen sahneleri ayrıca doğrular. BoundsScaleAndValidation, kullanıcının açıkça seçtiği 100 × 60 metre ölçeğinin gerçek actor boyutlarına aktarılmasını da denetler.', '',
         'Kontrol edilenler: ilk import, köprünün aynı actor üzerinde uzaması, ilgisiz actorların kimliği, ev çatısındaki elle materyal değişikliği, ayrı manuel dekor, tekrar importta nesne sayısı, eski revizyon reddi, geçersiz materyal/dosya yolu reddi, ölçek ve alan sınırı, kara/köprü çarpışması ve nehirde fiziksel boşluk.', '',
         '## Gerçek runtime kaydı','',
         '```text',
         'Scene r1 | 100x75 m | created 4 updated 0 unchanged 0 removed 0',
         'Scene r2 | 100x75 m | created 0 updated 1 unchanged 3 removed 0',
         '```','',
         'İki PNG gerçek Unreal render çıktısıdır. Karşılaştırma grafiği bunları yan yana sunar; kaynak PNG dosyaları korunur.', '',
         '![Gerçek motor görüntüleri](revision_comparison.png)', '',
         '## Fiziksel yürüyüş denemesi','',
         f"Sonuç: `{walk['success']}`; köprü zeminine temas: `{walk['touched_bridge']}`; havada kalma/düşme: `{walk['airborne_during_probe']}`.",
         f"Başlangıç X=22 m; son konum X={walk['final_position_cm'][0]/100:.3f} m, Y={walk['final_position_cm'][1]/100:.2f} m. Kayıtlı süre {walk['elapsed_s']:.3f} saniye; ilk 2 saniye hazırlık içerir.",
         'Girdi: sabit +X AddMovementInput; motorun gerçek CharacterMovement, kapsül ve çarpışması kullanıldı. NavMesh veya öğrenilmiş politika kullanılmadı. Köprü revizyonu aynı runtime koşusunda uygulanır; hareket sırasında köprü uzunluğu dışında geometri değişmez.', '',
         '![Yürüyüş konum kaydı](walk_trace.png)', '',
         '## Kapsam ve tekrar','',
         'Bu, tek sahnenin ilk C++ import/güncelleme ve fiziksel geçiş doğrulamasıdır. Genel dünya üretimi, gerçek çizim doğruluğu, RL öğrenme/genelleme, genel override çatışma çözümü veya paketlenmiş build başarısı göstermez.',
         'Tekrar: `Scripts/mvp.ps1 Build`, `Setup`, `Test`, `Capture`. Ham kayıtlar: `build.log`, `setup.log`, `tests.log`, `capture.log`, `Automation/index.json`, `walk_probe.json`.',
         'Ölçülü `world_dimensions.png` JSON diyagramıdır; gerçek motor PNG dosyaları `baseline_unreal.png` ve `revision_unreal.png` isimlerindedir.']
(out/'RESULTS.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
print('Saved Validation/RESULTS.md, revision_comparison.png, walk_trace.png')
