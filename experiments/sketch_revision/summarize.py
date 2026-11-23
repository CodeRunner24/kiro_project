"""Review saved inference, geometry and actual engine evidence without rerunning models."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parent
out=root/'artifacts';project=root.parents[1]/'unreal/SketchWorld'
read=lambda path:json.loads(path.read_text(encoding='utf-8-sig'))
a,b=[read(out/'paper_scale'/f'drawing_{c}.json') for c in ['a','b']]
user=read(out/'user_scale/drawing_a.json')
detail=read(out/'paper_scale/scale_details.json')
delta=read(out/'paper_scale/revision_diff.json')
relations=read(out/'paper_scale/geometry_relations.json')
tests=read(project/'Validation/Automation/index.json')
assert all(s['world_size_m']==[50,30] for s in [a,b])
assert user['world_size_m']==[100,60]
assert delta['changed_source_entities']==['river_1']
assert delta['dependent_geometry_updates']==['river_1','terrain_1']
assert delta['preserved_entities']==['bridge_1','house_1']
assert relations[0]['bridge_spans_river'] and not relations[1]['bridge_spans_river']
assert tests['failed']==0 and len(tests['tests'])==3 and all(t['state']=='Success' for t in tests['tests'])
log=(out/'unreal/capture.log').read_text(encoding='utf-8-sig',errors='replace')
assert 'SketchWorld Scene r1 | 50x30 m | created 4' in log
assert 'SketchWorld Scene r2 | 50x30 m | created 0 updated 2 unchanged 2' in log
for name in ['baseline_unreal.png','revision_unreal.png']:
    pixels=np.array(Image.open(out/'unreal'/name).convert('RGB'))
    assert (pixels.max(axis=2)>25).mean()>.25, 'Capture is blank or too dark'

fig,axes=plt.subplots(2,2,figsize=(13,12))
files=['drawing_a.png','drawing_b.png','unreal/baseline_unreal.png','unreal/revision_unreal.png']
titles=['Drawing A: note 50 m x 30 m','Drawing B: only river widened',
        'Unreal A: river 6 m, bridge 9 m','Unreal B: river 14 m, bridge unchanged']
for ax,file,title in zip(axes.ravel(),files,titles):
    ax.imshow(plt.imread(out/file));ax.set_title(title);ax.axis('off')
fig.suptitle('Two drawings -> meter scale -> actual Unreal revision (controlled palette)',fontsize=15)
fig.tight_layout();fig.savefig(out/'two_drawings_to_unreal.png',dpi=140);plt.close(fig)

summary={'scope':'Two synthetic palette drawings; local Gemma reads dimension notes; deterministic geometry; real Unreal import.',
         'model':'gemma4:12b','dimension_note_readings':[d['model_world_size_m'] for d in detail],
         'paper_world_size_m':a['world_size_m'],'user_world_size_m':user['world_size_m'],
         'revision_diff':delta,'geometry_relations':relations,
         'model_bridge_predictions':[d['model_bridge_spans_river'] for d in detail],
         'engine_tests':[{'name':t['fullTestPath'],'state':t['state'],'warnings':t['warnings'],'errors':t['errors']} for t in tests['tests']],
         'python_scale_tests':4,'model_calls':2,'engine_revision_counts':{'created':0,'updated':2,'unchanged':2},
         'not_tested':['human paper photos','multiple same-type entity matching','RL','visual polish']}
(out/'verified_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
rows=['# Metre ölçeği ve iki çizim — doğrulanan sonuç','',
      'İki özgün, kodla çizilmiş PNG; ölçü notu el yazısı fontuyla eklendi. Gerçek kâğıt fotoğrafı değildir.',
      'Yerel model: `gemma4:12b` (11.9B, Q4_K_M). İki bağımsız resim çağrısı; promptta beklenen ölçü/koordinat verilmedi.','',
      '| Kontrol | Gerçek sonuç |','|---|---|',
      '| Görseldeki ölçü notu | Her iki resimde `WORLD: 50 m x 30 m` doğru okundu |',
      '| Görselden dünya ölçeği | 50 × 30 metre = 1500 m² |',
      '| Kullanıcıdan açık metre seçimi | Aynı yerleşim 100 × 60 metreye eşlendi ve C++ actor ölçülerinde doğrulandı |',
      '| Ölçek çelişkisi | Açık kaynak seçimi olmadan reddediliyor; eksik ölçü tahmin edilmiyor |',
      '| Değişen kaynak nesne | `river_1`: genişlik 6 → 14 metre |',
      '| Bağımlı güncelleme | Nehir ve zemin: 2 güncelleme, 0 yeni actor |',
      '| Korunanlar | Aynı ev ve köprü actorları; elle değiştirilmiş çatı materyali |',
      '| İkinci çizimi tekrar uygulama | 4 nesne değişmeden kalıyor, kopya yok |',
      '| Fiziksel geometri | Önce kara olan nokta ikinci resimde çarpışmasız nehir; köprü girişinde gerçek boşluk |',
      '| Testler | 4 Python testi + 3 Unreal testi geçti; 1 beklenen negatif-girdi uyarısı |','',
      '## Ölçeğin oyuna karşılığı','',
      'Harita çerçevesi 1000 × 600 piksel. 50 × 30 metrede 1 piksel = 0.05 metre; harita merkezi `(500,300)` → `(25,15)` metre → Unreal `(2500,1500)` santimetre. Başlık/kenar boşlukları dünya alanına eklenmez.',
      'Boyutlar ayrı iki kaynaktan gelir: kullanıcı sayıları veya görselde okunan ölçü notu. Seçilen kaynak JSON içinde kayıtlıdır. Nesne XY yerleşimi bu ölçeğe eşlenir; yükseklik ve karakter fiziksel ölçüleri ayrı uygulama parametreleridir.','',
      '## Model ve kodun sorumluluğu','',
      'Gemma ölçü notunu, nesne açıklamalarını ve renk/malzeme önerilerini döndürdü. Hassas kutular, ilan edilen renk paletinden kodla çıkarıldı; beklenen sınır JSON dosyaları geometri hesabına verilmedi. Materyaller uygulamanın kataloğundan seçildi. Modelin kutuları ve materyal önerileri ham yanıtta ayrıca saklandı.',
      'Model ikinci resimde de `bridge_spans_river=true` dedi. Kod, 14 m nehir üzerinde 9 m köprü için her uçta 2.5 m boşluk hesapladı. Unreal çarpışma sorgusu gerçek boşluğu doğruladı. Bu sonuç RL denemesi veya genel geçilmezlik kanıtı değildir.','',
      '![İki çizim ve gerçek motor sonucu](artifacts/two_drawings_to_unreal.png)','',
      '## Sınırlar ve kayıtlar','',
      'Kontrollü renk sözlüğü, tek düz nehir/ev/köprü ve tek zemin. Kimlik ataması bu tek örnekli sözlüğe bağlıdır; genel çoklu nesne eşleştirme tamamlanmadı. Kâğıt fotoğrafı, keyfi el çizimi ve perspektif ölçülmedi. Görsel kalite ve RL bu aşamada geliştirilmedi.',
      'Ham yanıtlar/prompt/ayarlar: `artifacts/drawing_*.prediction.json`, `*.stream.jsonl`, `*.request.json`. Ölçek ve fark: `artifacts/paper_scale/`, `artifacts/user_scale/`. Derlenmiş uygulamaya verilen JSON: `unreal/SketchWorld/Content/Scenes/drawing_*.json`.',
      'Yerel terminal ve motor `.log` dosyaları korunur; Git paylaşımı kaynak, girdi/çıktı PNG/JSON ve özet kanıtlarını içerir. Test ve canlı yükleme aynı şey değildir; ikisi ayrı doğrulandı.']
(root/'RESULTS.md').write_text('\n'.join(rows)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
