"""Sketch World Studio (R-18, R-29): drawing -> interpretation -> your choices -> Unreal world -> RL playtest -> revision.

R-29 "monster lab": four steps (Draw, Bring to life, Test, Fix), one screen and one primary action at a time, the
monster's body parts show which technology ran, every detail sits behind the closed "Lab notes" expander.
English first with a TR toggle. Every result shown comes from pipeline.py (real code, Unreal or the editor's MCP server);
a control that cannot run is not shown, its reason is shown as text (editor closed).
Run:  ./apps/studio/start.ps1      (http://localhost:3017)
"""
import asyncio
import json
import shutil
import sys
import time
from pathlib import Path

import reflex as rx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pipeline as P  # noqa: E402
import demo_worlds as Demo  # noqa: E402
import map_tests as MapTests  # noqa: E402

MATERIALS = ["grass", "water", "wood", "brick", "mud", "stone"]
TYPE = {
    "en": dict(terrain="terrain", river="river", bridge="bridge", house="house", forest="forest", road="road", rock="rock", fence="fence",
               lake="lake", tower="tower", hill="hill", meadow="meadow", field="field", sand="sand", windmill="windmill",
               watermill="watermill", well="well", campfire="campfire", tent="tent", lamp="lamp", stall="stall",
               checkpoint="checkpoint", collectible="collectible"),
    "tr": dict(terrain="zemin", river="nehir", bridge="köprü", house="ev", forest="orman", road="yol", rock="kaya", fence="çit",
               lake="göl", tower="kule", hill="tepe", meadow="çayır", field="tarla", sand="kum", windmill="yel değirmeni",
               watermill="su değirmeni", well="kuyu", campfire="kamp ateşi", tent="çadır", lamp="fener", stall="tezgâh",
               checkpoint="kontrol noktası", collectible="toplanabilir nesne"),
}
VARIANT_LABEL = {
    "en": dict(lawn="Lawn", meadow_flowers="Flower meadow", dry_grass="Dry grass", autumn="Autumn", oak="Oak", pine="Pine", mixed="Mixed",
               wood="Wood", stone="Stone", brick="Brick", dirt="Dirt", cobble="Cobblestone", stone_square="Square stone", hexagon="Hexagonal",
               haunted="Haunted", timber_gable="Timber gable", stone_gable="Stone gable", red_awning="Red awning",
               green_awning="Green awning", open_counter="Open counter", closed="Closed tent", open="Open tent",
               compact="Compact tent", round="Rounded stone", slab="Stone slab"),
    "tr": dict(lawn="Çimen", meadow_flowers="Çiçekli çayır", dry_grass="Kuru ot", autumn="Sonbahar", oak="Meşe", pine="Çam", mixed="Karışık",
               wood="Ahşap", stone="Taş", brick="Tuğla", dirt="Toprak", cobble="Arnavut kaldırımı", stone_square="Kare taş", hexagon="Altıgen",
               haunted="Perili", timber_gable="Ahşap beşik çatı", stone_gable="Taş ev, beşik çatı", red_awning="Kırmızı tente",
               green_awning="Yeşil tente", open_counter="Açık tezgâh", closed="Kapalı çadır", open="Açık çadır",
               compact="Küçük çadır", round="Yuvarlak kaya", slab="Yassı kaya"),
}
T = {
    "en": dict(
        tagline="The lab that brings your drawing to life",
        bulb_draw="Draw", bulb_life="Bring to life", bulb_test="Test", bulb_fix="Fix",
        tn_hand="Hand", tt_hand="your drawing", tn_eyes="Eyes", tt_eyes="Computer vision", tn_brain="Brain", tt_brain="Gemma 4 + SAM 3.1",
        tn_heart="Heart", tt_heart="Unreal Engine 5.8", tn_legs="Legs", tt_legs="PPO tester", tn_arms="Arms", tt_arms="Kiro MCP tools",
        part_hand="Your drawing on the table. Lit once a drawing is loaded.",
        b_draw_lead="Zzz…", b_draw="Give me a map and pull the switch.",
        b_life_lead="I can see it!", b_life_a=" objects and a red route. Check what I am unsure about, then build the world.",
        b_life_noroute=" objects, but no red route.",
        b_alive="It's alive!", night_line="Night: a moon was drawn.",
        b_test_lead="Ready to walk!", b_test_a="World r", b_test_b=" is ready. Pull the switch: my legs walk your red route in Unreal Engine.",
        b_fixed_lead="Repair applied.", b_fixed_a="Test world r", b_fixed_b=" again.",
        b_fix_lead="I can fix it.",
        b_rev_lead="Draw the next version.",
        b_rev="Change the paper and upload it again. Only changed objects update; your edits and choices stay.",
        btn_life="Bring it to life", btn_build="Build the world", btn_test="Start playtest", btn_retest="Test again",
        btn_fix="Repair this route", btn_apply_fix="Apply the fix", btn_patch="Apply patch", btn_next="Draw the next version",
        syn_code="Code-drawn example, not a hand drawing", syn_image="Image-generated example, not a hand drawing", syn_upload="Your photo",
        fix_note="The Studio applies this fix with the same world-store functions the sketch-world MCP tools call. "
                 "It does not run the Kiro agent; the MCP call for Kiro is in Lab notes.",
        gauge_title="Crossing meter", why="Why", the_fix="The fix", before="before", after="after", bridge_word="bridge",
        river_word="river", fix_line="Bridge ",
        ln_draw="Lab notes: world size, scale note, Fast CV or Hybrid, notebook",
        ln_life="Lab notes: your look choices, objects and inspector, height notes, notebook",
        ln_test="Lab notes: tester choice, looks, objects and inspector, timeline, notebook",
        ln_result_a="Lab notes: job ", ln_result_b=" start jitter, fall points, full results, timeline",
        ln_fix="Lab notes: the same fix as a sketch-world MCP call for Kiro, notebook",
        ln_rev="Lab notes: match costs, notebook",
        hint_draw="My eyes read the objects and the red route from your drawing.", hint_pick="Pick an example or upload a photo first.",
        hint_life="Looks per type, the object list and the inspector are in Lab notes.",
        hint_test="10 seeded runs per tester: a learned PPO tester and a hand-written reference (not RL).",
        hint_rev="Pick an example or upload the next drawing.",
        upload_btn="↑ Upload a photo of your map", rev_upload="↑ Upload the next drawing", placeholder="Your map appears here",
        back="Back", back_world="Back to my world", not_tested_caption="Drawing with the extracted objects (not tested yet)",
        job="job", jitter="start jitter",
        drop="Drop a photo here", drop_hint="JPG / PNG · red pen route, note “WORLD: 60 m x 40 m” in a corner", upload="Upload",
        or_example="or an example (none is a real hand drawing):", drawing_caption="What the system sees: outlines are objects, the magenta line is the red route",
        objects="Objects", objects_hint="Click an object to inspect it; ‘?’ = needs your confirmation.",
        interpret_title="Interpret", interpret_sub="Gemma reads the scale note; geometry comes from CV or SAM 3.1 + Gemma checks.",
        world_size="World size (m)", gemma="Gemma reads the note", note_on_drawing="Note on the drawing: ", method="Geometry method",
        cv="Fast CV", hybrid="Hybrid SAM 3.1 + Gemma · about 2 min", interpret_btn="Interpret drawing",
        notes_btn="Read height notes (Gemma)", notes_hint="Optional: Gemma reads written notes such as ‘H 6 m’; code parses the number; you confirm.",
        world_title="World", world_sub="Your choices, then the validated scene becomes a versioned world.",
        choices="Your choices", choices_hint="Pick a look per type. Thumbnails are real Unreal captures of a test fixture.",
        standard="Standard", standard_after="The standard look can be restored only before the world is built.",
        confirm_title="Needs your confirmation", confirm_none="Nothing to confirm.", confirm_btn="Confirm", delete_btn="Delete",
        extend_btn="Extend to reach both banks",
        change_type="change type", type_locked="type changes only before the world is built",
        unconfirmed=" unconfirmed item(s); you can still build.", build_btn="Build world", revision="revision",
        test_title="Playtest", test_sub="A learned PPO tester and a hand-written reference walk your red route in Unreal.",
        tester="Tester", walking="Walking tester", jumping="Jumping tester", test_btn="Start playtest",
        cols=("tester", "success", "successful-run time", "fall point (last ground)", "crossed bridge", "jumps"),
        test_note="Each tester walks 10 times; runs differ only in the start (within 0.5 m, seeded). k/N is for this world and route, "
                  "not a general success rate. Red X on the map = last ground point before a fall. A bridge counts only as land → bridge → "
                  "other bank. A fall does not prove the route is impossible.",
        rev_title="Revise by drawing", rev_sub="Change the paper and upload again: only changed objects update; your edits and choices stay.",
        rev_drop="Drop the second drawing", compare="Compare", example="Example: ", changes="Changes found",
        no_changes="No changes: both drawings describe the same world.", ambiguous="Ambiguous identity matches (please check)",
        no_ambiguous="No ambiguous matches.", reshaped="Shape changes since the last revision (please check)",
        checked="I checked the matches and shape changes", apply_rev="Apply patch",
        apply_keep="Apply, keep my edits", conflicts="Conflicts with your edits", preserved="Kept as your choices/edits",
        if_fall="If the test fails:", suggest_fix="Suggest fix", apply_fix="Apply suggestion",
        mcp_call="Same fix as a sketch-world MCP call for the Kiro agent (the Studio does not run the agent):",
        retest="Then start the playtest again.",
        view_render="Unreal render", view_video="RL video", view_editor="Editor capture", view_plot="Playtest map",
        render_btn="Render in Unreal (~30 s, opens a window)", editor_btn="Show in Unreal Editor", play_btn="Play it yourself", race_btn="Race the tester", export_btn="Export playtest",
        video_btn="Video from the tester's view (~45 s, opens a window)", need_world="Build the world first.",
        part_cv="OpenCV: colours, outlines and the red route. Lit after an interpretation in this session.",
        part_sam="SAM 3.1 masks (Hybrid mode). Lit after a hybrid interpretation in this session.",
        part_gemma="Gemma 4, local through Ollama: reads the scale and height notes, checks the hybrid masks. Lit after a real Gemma answer.",
        part_unreal="Unreal Engine 5.8: render, playtest physics, video, editor. Lit after a real engine result.",
        part_ppo="Learned PPO tester (Stable Baselines3). Lit after a playtest or video. The reference controller is hand-written, not RL.",
        part_mcp="The Unreal Editor's own MCP server (:8001), which the Kiro agent also uses. Lit after a real editor sync and viewport capture through it. "
                 "The Studio does not run the Kiro agent.",
        part_legend=" · Yellow glow = running; red = the last test failed.",
        render_caption="Unreal Engine 5.8, the engine's own image (perspective)",
        video_caption="Real Unreal, chase camera — ", editor_caption="Unreal Editor viewport capture (engine render) — ",
        plot_caption="Recorded movement (top-down)", play_note="A game window opens; the same character, you control it.",
        inspector="Inspector", inspector_empty="Select an object on the left.", type="type", size="size", height="height", yaw="yaw",
        material="material", variant="look", provenance="provenance", geometry="geometry", flagged="needs confirmation: ",
        confirm_height="Confirm suggested height", quick_edit="Manual edit: house roof/material = stone",
        notebook="Lab notebook", notebook_hint="Every step is logged with its real output (entries in Turkish).",
        notebook_empty="Nothing yet. Start with a drawing.", timeline="Revision timeline", timeline_empty="No world yet.",
        working="working…", close="Close", editor_checking="checking the editor…", recheck="Check again"),
    "tr": dict(
        tagline="Çizimine can veren laboratuvar",
        bulb_draw="Çiz", bulb_life="Can ver", bulb_test="Test et", bulb_fix="Düzelt",
        tn_hand="El", tt_hand="çizimin", tn_eyes="Gözler", tt_eyes="Bilgisayarlı görü", tn_brain="Beyin", tt_brain="Gemma 4 + SAM 3.1",
        tn_heart="Kalp", tt_heart="Unreal Engine 5.8", tn_legs="Bacaklar", tt_legs="PPO karakteri", tn_arms="Kollar", tt_arms="Kiro MCP araçları",
        part_hand="Masadaki çizimin. Bir çizim yüklenince yanar.",
        b_draw_lead="Zzz…", b_draw="Bana bir harita ver ve şalteri indir.",
        b_life_lead="Görüyorum!", b_life_a=" nesne ve bir kırmızı rota. Emin olmadıklarıma bak, sonra dünyayı kur.",
        b_life_noroute=" nesne var ama kırmızı rota yok.",
        b_alive="Yaşıyor!", night_line="Gece: bir ay çizilmiş.",
        b_test_lead="Yürümeye hazırım!", b_test_a="Dünya r", b_test_b=" hazır. Şalteri indir: bacaklarım kırmızı rotanı Unreal Engine'de yürüsün.",
        b_fixed_lead="Düzeltme uygulandı.", b_fixed_a="Dünya r", b_fixed_b=" için testi tekrarla.",
        b_fix_lead="Bunu düzeltebilirim.",
        b_rev_lead="Sonraki sürümü çiz.",
        b_rev="Kâğıtta değiştir ve yeniden yükle. Yalnız değişen nesneler güncellenir; düzenlemelerin ve seçimlerin korunur.",
        btn_life="Canlandır", btn_build="Dünyayı kur", btn_test="Testi başlat", btn_retest="Yeniden test et",
        btn_fix="Bu rotayı düzelt", btn_apply_fix="Düzeltmeyi uygula", btn_patch="Yamayı uygula", btn_next="Sonraki sürümü çiz",
        syn_code="Kodla çizilmiş örnek, el çizimi değil", syn_image="Görüntü üretimiyle yapılmış örnek, el çizimi değil",
        syn_upload="Senin fotoğrafın",
        fix_note="Studio bu düzeltmeyi sketch-world MCP araçlarının çağırdığı aynı dünya deposu fonksiyonlarıyla uygular. "
                 "Kiro ajanını çalıştırmaz; Kiro için MCP çağrısı Laboratuvar notlarında.",
        gauge_title="Geçiş göstergesi", why="Neden", the_fix="Düzeltme", before="önce", after="sonra", bridge_word="köprü",
        river_word="nehir", fix_line="Köprü ",
        ln_draw="Laboratuvar notları: dünya ölçüsü, ölçü notu, Hızlı CV ya da Hibrit, defter",
        ln_life="Laboratuvar notları: görünüm seçimlerin, nesneler ve nesne bilgisi, yükseklik notları, defter",
        ln_test="Laboratuvar notları: test karakteri, görünümler, nesneler ve nesne bilgisi, zaman çizelgesi, defter",
        ln_result_a="Laboratuvar notları: iş ", ln_result_b=" başlangıç sapması, düşme noktaları, tüm sonuçlar, zaman çizelgesi",
        ln_fix="Laboratuvar notları: Kiro için aynı düzeltme sketch-world MCP çağrısı olarak, defter",
        ln_rev="Laboratuvar notları: eşleşme maliyetleri, defter",
        hint_draw="Gözlerim çizimindeki nesneleri ve kırmızı rotayı okur.", hint_pick="Önce bir örnek seç ya da fotoğraf yükle.",
        hint_life="Tür başına görünümler, nesne listesi ve nesne bilgisi Laboratuvar notlarında.",
        hint_test="Her karakter için 10 seed'li koşu: öğrenilmiş PPO karakteri ve elle yazılmış referans (RL değil).",
        hint_rev="Bir örnek seç ya da sonraki çizimi yükle.",
        upload_btn="↑ Haritanın fotoğrafını yükle", rev_upload="↑ Sonraki çizimi yükle", placeholder="Haritan burada görünür",
        back="Geri", back_world="Dünyama dön", not_tested_caption="Çıkarılan nesnelerle çizim (henüz test edilmedi)",
        job="iş", jitter="başlangıç sapması",
        drop="Fotoğrafı buraya bırak", drop_hint="JPG / PNG · kırmızı kalemle rota, köşede “WORLD: 60 m x 40 m”", upload="Yükle",
        or_example="ya da örnek (hiçbiri gerçek el çizimi değil):", drawing_caption="Sistemin gördüğü: çizgiler nesneler, pembe çizgi kırmızı rota",
        objects="Nesneler", objects_hint="İncelemek için bir nesneye tıkla; ‘?’ = onayın gerekiyor.",
        interpret_title="Yorum", interpret_sub="Gemma ölçü notunu okur; geometri CV ya da SAM 3.1 + Gemma denetimiyle çıkar.",
        world_size="Dünya ölçüsü (m)", gemma="Gemma okusun", note_on_drawing="Çizimdeki not: ", method="Geometri yöntemi",
        cv="Hızlı CV", hybrid="Hibrit SAM 3.1 + Gemma · yaklaşık 2 dk", interpret_btn="Çizimi yorumla",
        notes_btn="Yükseklik notlarını oku (Gemma)", notes_hint="İsteğe bağlı: Gemma ‘H 6 m’ gibi yazılı notları okur; sayıyı kod çıkarır; sen onaylarsın.",
        world_title="Dünya", world_sub="Önce seçimlerin; sonra doğrulanan sahne sürümlü dünyaya dönüşür.",
        choices="Senin seçimlerin", choices_hint="Her tür için bir görünüm seç. Küçük resimler bir test sahnesinin gerçek Unreal görüntüleridir.",
        standard="Standart", standard_after="Standart görünüme yalnız dünya oluşturulmadan önce dönülebilir.",
        confirm_title="Onayın gerekiyor", confirm_none="Onaylanacak bir şey yok.", confirm_btn="Onayla", delete_btn="Sil",
        extend_btn="İki kıyıya uzat",
        change_type="türü değiştir", type_locked="tür yalnız dünya oluşturulmadan önce değişir",
        unconfirmed=" onaylanmamış öğe; yine de oluşturabilirsin.", build_btn="Dünyayı oluştur", revision="revizyon",
        test_title="Gerçek fizik testi", test_sub="Öğrenilmiş PPO karakteri ve elle yazılmış referans, çizdiğin kırmızı rotayı Unreal'da yürür.",
        tester="Test karakteri", walking="Yürüyen karakter", jumping="Zıplayan karakter", test_btn="Testi başlat",
        cols=("kontrolcü", "başarı", "başarılı koşu süresi", "düşme noktası (son zemin)", "köprüden geçti", "zıplama"),
        test_note="Her kontrolcü 10 kez yürür; koşular yalnız başlangıçta (0,5 m içinde, seed'li) farklıdır. k/N bu dünya ve rota içindir, "
                  "genel başarı oranı değildir. Haritadaki kırmızı X'ler düşmeden önceki son zemin noktasıdır. Köprü başarısı yalnız kara → köprü → "
                  "karşı kara sırasıyla sayılır. Düşmek yolun imkânsız olduğunu kanıtlamaz.",
        rev_title="Çizerek geliştir", rev_sub="Kâğıtta değiştir, yeniden yükle: yalnız değişen nesneler güncellenir, düzenlemelerin ve seçimlerin korunur.",
        rev_drop="İkinci çizimi bırak", compare="Karşılaştır", example="Örnek: ", changes="Bulunan değişiklikler",
        no_changes="Değişiklik yok: iki çizim aynı dünyayı tarif ediyor.", ambiguous="Belirsiz kimlik eşleşmeleri (lütfen kontrol et)",
        no_ambiguous="Belirsiz eşleşme yok.", reshaped="Son revizyondan beri şekli değişenler (lütfen kontrol et)",
        checked="Eşleşmeleri ve şekil değişikliklerini kontrol ettim", apply_rev="Yamayı uygula",
        apply_keep="Uygula, düzenlemelerimi koru", conflicts="Düzenlemelerinle çakışanlar", preserved="Seçimin/düzenlemen olarak korunanlar",
        if_fall="Test düşerse:", suggest_fix="Düzeltme öner", apply_fix="Öneriyi uygula",
        mcp_call="Aynı düzeltme, Kiro ajanı için sketch-world MCP çağrısı olarak (Studio ajanı çalıştırmaz):",
        retest="Sonra testi yeniden başlat.",
        view_render="Unreal görüntüsü", view_video="RL videosu", view_editor="Editör görüntüsü", view_plot="Test haritası",
        render_btn="Unreal'da göster (~30 s, pencere açılır)", editor_btn="Unreal Editor'de göster", play_btn="Kendin oyna", race_btn="Karakterle yarış", export_btn="Testi dışa aktar",
        video_btn="Karakterin gözünden video (~45 s, pencere açılır)", need_world="Önce dünyayı oluştur.",
        part_cv="OpenCV: renkler, dış hatlar ve kırmızı rota. Bu oturumda bir yorumdan sonra yanar.",
        part_sam="SAM 3.1 maskeleri (Hibrit mod). Bu oturumda hibrit yorumdan sonra yanar.",
        part_gemma="Gemma 4, Ollama ile yerel: ölçü ve yükseklik notlarını okur, hibrit maskeleri denetler. Gerçek bir Gemma yanıtından sonra yanar.",
        part_unreal="Unreal Engine 5.8: görüntü, test fiziği, video, editör. Gerçek bir motor sonucundan sonra yanar.",
        part_ppo="Öğrenilmiş PPO karakteri (Stable Baselines3). Test ya da videodan sonra yanar. Referans kontrolcü elle yazılmıştır, RL değildir.",
        part_mcp="Unreal Editor'ün kendi MCP sunucusu (:8001); Kiro ajanı da bunu kullanır. Bu sunucu üzerinden gerçek bir editör aktarımı ve görüntü yakalamadan sonra yanar. "
                 "Studio Kiro ajanını çalıştırmaz.",
        part_legend=" · Sarı ışık = çalışıyor; kırmızı = son test başarısız.",
        render_caption="Unreal Engine 5.8 — motorun kendi görüntüsü (perspektif)",
        video_caption="Gerçek Unreal, takip kamerası — ", editor_caption="Unreal Editor görüntü yakalama (motor görüntüsü) — ",
        plot_caption="Kaydedilen hareket (kuşbakışı)", play_note="Bir oyun penceresi açılır; aynı karakteri sen yönetirsin.",
        inspector="Nesne", inspector_empty="Soldan bir nesne seç.", type="tür", size="boyut", height="yükseklik", yaw="açı",
        material="malzeme", variant="görünüm", provenance="kaynak", geometry="geometri", flagged="onay gerekiyor: ",
        confirm_height="Önerilen yüksekliği onayla", quick_edit="Elle düzenle: ev çatısı/malzeme = taş",
        notebook="Laboratuvar defteri", notebook_hint="Her adım gerçek çıktısıyla kaydedilir.",
        notebook_empty="Henüz bir şey yok. Bir çizimle başla.", timeline="Revizyon zaman çizelgesi", timeline_empty="Henüz dünya yok.",
        working="çalışıyor…", close="Kapat", editor_checking="editör kontrol ediliyor…", recheck="Yeniden dene"),
}


def publish(sess_id, src):
    """Copy a session file into Reflex's upload dir under a unique name (cache-safe) and return the relative path."""
    d = rx.get_upload_dir() / sess_id; d.mkdir(parents=True, exist_ok=True)
    name = f"{Path(src).stem}_{int(time.time() * 1000)}{Path(src).suffix}"
    shutil.copy(src, d / name)
    return f"{sess_id}/{name}"


def geometry_text(e, lang):
    tr = lang == "tr"
    if e["type"] == "river" and e.get("path_m"):
        return (f"kıvrımlı nehir: orta çizgi polyline, {len(e['path_m'])} nokta, genişlik {e['width_m']:.2f} m (şema 3)" if tr else
                f"curved river: centerline polyline, {len(e['path_m'])} points, width {e['width_m']:.2f} m (schema 3)")
    if e.get("outline_m"):
        return (f"dış hat polygon, {len(e['outline_m'])} nokta (şema 3)" if tr else f"outline polygon, {len(e['outline_m'])} points (schema 3)")
    if e.get("path_m"):
        w = f", {'genişlik' if tr else 'width'} {e['width_m']:.1f} m" if e.get("width_m") else ""
        return f"polyline, {len(e['path_m'])} {'nokta' if tr else 'points'}{w}"
    if e.get("tree_points_m"):
        return f"{len(e['tree_points_m'])} {'çizilmiş ağaç' if tr else 'drawn trees'}"
    return "kutu (merkez + boyut)" if tr else "box (center + size)"


class S(rx.State):
    lang: str = "en"
    sid: str = ""
    busy: str = ""
    error: str = ""
    drawing: str = ""
    frame_note: str = ""
    width_m: str = "60"
    height_m: str = "40"
    scale_note: str = ""
    mode: str = "cv"
    overlay: str = ""
    entities: list[dict[str, str]] = []
    selected: str = ""
    insp: dict[str, str] = {}
    route_info: str = ""
    world_rev: int = 0
    tested_rev: int = 0
    bridge_en: str = ""
    bridge_tr: str = ""
    crossing_en: str = ""
    crossing_tr: str = ""
    choice_types: list[str] = []
    choice_current: dict[str, str] = {}
    choice_ids: dict[str, str] = {}
    confirm_items: list[dict[str, str]] = []
    render: str = ""
    view_tab: str = "render"
    tester: str = P.STUDIO_CONTROLLER
    job: str = ""
    phase: str = ""
    progress: int = 0
    results_en: list[dict[str, str]] = []
    results_tr: list[dict[str, str]] = []
    plot: str = ""
    video: str = ""
    video_note: str = ""
    editor_ok: bool = False
    editor_reason: str = ""
    editor_img: str = ""
    editor_note: str = ""
    play_note: str = ""
    race_ready: bool = False
    rev_overlay: str = ""
    rev_ops: list[str] = []
    rev_planned: bool = False
    ambiguous: list[dict[str, str]] = []
    reshaped: list[dict[str, str]] = []
    matches_checked: bool = False
    interp_mode: str = ""
    notes_read: bool = False
    conflicts: list[str] = []
    preserved: list[str] = []
    fix_text: str = ""
    fix_choices: list[dict[str, str]] = []
    fix_choice: str = ""
    fix_before: str = ""
    fix_after: str = ""
    water_pending: bool = False
    water_form: bool = False
    map_entities: list[dict[str, str]] = []
    undo_targets: list[int] = []
    route_issue_en: str = ""
    route_issue_tr: str = ""
    fix_call: str = ""
    timeline_items: list[dict[str, str]] = []
    log: list[dict[str, str]] = []
    zoom: str = ""
    # R-29 UI state (no pipeline data): which screen is shown, the plain-language verdict, the crossing meter, bridge sketches
    revising: bool = False
    view_draw: bool = False
    notes_open: bool = False
    fixed_rev: int = 0
    example_name: str = ""
    drawing_kind: str = ""
    example_thumbs: list[dict[str, str]] = []
    verdict_en: dict[str, str] = {}
    verdict_tr: dict[str, str] = {}
    lines_en: list[dict[str, str]] = []
    lines_tr: list[dict[str, str]] = []
    gauge_k: int = 0
    gauge_n: int = 0
    all_success: bool = False
    learned_fail: bool = False
    seed: str = ""
    jitter: str = ""
    sketch: dict[str, str] = {}
    sketch_before: dict[str, str] = {}
    zap: bool = False      # R-32: the world was just built -> one lightning flash and "It's alive!"
    night: bool = False    # R-32: time_of_day night
    fix_ready: bool = False
    route_edit: str = ""
    route_draft: list[list[float]] = []
    route_bad_start: bool = False
    ink_marks: list[dict[str, str]] = []
    ink_scanned: bool = False
    interpretation_phase: str = ""
    editor_pull_token: str = ""
    editor_pull_rows: list[str] = []
    editor_pull_conflict: bool = False
    editor_pull_pending: bool = False
    editor_pull_message: str = ""
    fix_m: str = ""
    demo_key: str = ""
    demo_ticket: str = ""
    map_cases: list[dict[str, str]] = []
    map_checkpoints: list[str] = ["—"]
    map_stalls: list[str] = ["—"]
    map_name: str = ""
    map_checkpoint: str = "—"
    map_goal: str = "—"
    map_job_label: str = ""
    map_trace: str = ""
    map_case_id: str = ""
    map_runs: list[dict[str, str]] = []
    map_run_index: int = 0
    map_repair: dict = {}

    @rx.var
    def has_map_repair(self) -> bool:
        return bool(self.map_repair)

    def _base_screen(self):
        if self.drawing == "" or self.overlay == "":
            return "draw"
        if self.world_rev == 0:
            return "life"
        if self.revising:
            return "revise"
        if self.fix_text != "":
            return "fix"
        return "result" if self.tested_rev == self.world_rev else "test"

    def _stage(self, screen):
        if screen in ("test", "result") and self.world_rev > 0 and self.fixed_rev == self.world_rev:
            return 3  # this revision was made by "Apply the fix"
        return dict(draw=0, life=1, test=2, result=2, revise=2, fix=3)[screen]

    @rx.var
    def screen(self) -> str:
        """R-29: draw | life | test | result | revise | fix, derived from what exists (one screen at a time)."""
        return "draw" if self.view_draw else self._base_screen()

    @rx.var
    def stage(self) -> int:
        """The lit bulb: 0 Draw, 1 Bring to life, 2 Test, 3 Fix."""
        return self._stage("draw" if self.view_draw else self._base_screen())

    @rx.var
    def base_stage(self) -> int:
        """The stage of the current world, ignoring "pick another drawing" (view_draw)."""
        return self._stage(self._base_screen())

    @rx.var
    def tags(self) -> dict[str, str]:
        return self._tags()

    @rx.var
    def mood(self) -> str:
        return self._mood()

    @rx.var
    def monster_cls(self) -> str:
        return f"monster-wrap mood-{self._mood()} " + " ".join(f"{k}-{v}" for k, v in self._tags().items())

    def _tags(self):
        """R-29 monster parts: off | on | now (running) | fail (the learned tester fell in the last test of this revision)."""
        p, m = self._parts(), dict(running="now", done="on", idle="off")
        brain = "now" if "running" in (p["gemma"], p["sam"]) else "on" if "done" in (p["gemma"], p["sam"]) else "off"
        tested = self.world_rev > 0 and self.tested_rev == self.world_rev
        legs = "fail" if tested and self.learned_fail and self.busy != "playtest" else m[p["ppo"]]
        return dict(hand="now" if self.drawing == "" else "on", eyes=m[p["cv"]], brain=brain, heart=m[p["unreal"]], legs=legs,
                    arms=m[p["mcp"]])  # arms: only a real sync through the Unreal Editor's MCP server

    def _mood(self):
        if self.drawing == "" or self.overlay == "":
            return "asleep"
        if self.world_rev > 0 and self.tested_rev == self.world_rev:
            return "happy" if self.all_success else "worried"
        return "awake"

    @rx.var
    def needle_rot(self) -> str:
        frac = self.gauge_k / self.gauge_n if self.gauge_n else 0
        return f"rotate({frac * 180 - 90:.1f}deg)"

    @rx.var
    def job8(self) -> str:
        return self.job[:8]

    @rx.var
    def has_sketch(self) -> bool:
        return "rl" in self.sketch

    @rx.var
    def has_sketch_before(self) -> bool:
        return "rl" in self.sketch_before

    @rx.var
    def unconfirmed(self) -> int:
        return len(self.confirm_items)

    @rx.var
    def apply_blocked(self) -> bool:
        """R-14 ambiguous matches and R-12/R-13 shape changes both need the user's check before the patch is applied."""
        return self.water_pending or ((len(self.ambiguous) > 0 or len(self.reshaped) > 0) and not self.matches_checked) or self.busy != ""

    @rx.var
    def parts(self) -> dict[str, str]:
        return self._parts()

    def _parts(self):
        """'running' while a part's step runs, 'done' once it produced a real result in this session, else 'idle'."""
        b, hybrid = self.busy, self.mode == "hybrid"
        extracting = b in ("interpret", "revision")

        def st(running, done):
            return "running" if running else "done" if done else "idle"
        return dict(
            cv=st(extracting, self.interp_mode != ""),  # CV extracts the red route in both modes
            sam=st(extracting and hybrid, self.interp_mode == "hybrid"),
            gemma=st(b in ("gemma", "notes") or (extracting and hybrid), self.scale_note != "" or self.notes_read or self.interp_mode == "hybrid"),
            unreal=st(b in ("render", "video", "playtest", "editor"),
                      self.render != "" or self.video != "" or len(self.results_en) > 0 or self.editor_img != ""),
            ppo=st(b in ("playtest", "video"), len(self.results_en) > 0 or self.video != ""),
            mcp=st(b == "editor", self.editor_img != ""))

    # ---------- helpers ----------
    def _sess(self):
        if not self.sid:
            self.sid = P.Session().id
        return P.Session(self.sid)

    def _refresh(self, sess):
        self.log = [dict(time=time.strftime("%H:%M:%S", time.localtime(x["t"])), kind=x["kind"], text=x["text"]) for x in sess.read_log()][::-1]
        en, tr = P.timeline(sess, "en"), P.timeline(sess, "tr")
        self.timeline_items = [dict(revision=a["revision"], en=a["badge"], tr=b["badge"], cls=a["cls"]) for a, b in zip(en, tr)]
        self.race_ready = bool(en) and en[-1]["cls"] != "none"  # R-33: the current (last) revision has a playtest result
        self._refresh_map_cases(sess)

    def _refresh_map_cases(self, sess):
        self.map_cases = [{**row, "missed": "1" if row["missed"] else ""}
                          for row in MapTests.cards(sess, self.world_rev)] if self.world_rev else []

    def _load_scene(self, sess):
        scene = P._scene(sess)
        world = P.STORE.effective(P.world_name(sess)) if self.world_rev > 0 and P.world_name(sess) in P.STORE.list() else scene
        width, height = world["world_size_m"]
        self.map_checkpoints = ["—", *[e["id"] for e in world["entities"] if e["type"] == "checkpoint"]]
        self.map_stalls = ["—", *[e["id"] for e in world["entities"] if e["type"] == "stall"]]
        self.map_entities = [
            dict(id=e["id"], x=f"{100 * e['center_m'][0] / width:.4f}%", y=f"{100 * e['center_m'][1] / height:.4f}%",
                 movable="1" if self.world_rev and e["type"] in P.YAW_TYPES and not e["id"].startswith("placed_") else "")
            for e in world["entities"] if e["type"] not in ("terrain", "river", "forest", "road", "fence")
        ]
        self.entities = [dict(id=e["id"], type_en=TYPE["en"].get(e["type"], e["type"]), type_tr=TYPE["tr"].get(e["type"], e["type"]),
                              flag="?" if e.get("needs_confirmation") else "") for e in world["entities"]]
        r = world.get("route_m") or []
        self.route_info = f"{len(r)}" if r else "0"
        self.route_issue_en = self.route_issue_tr = ""
        self.route_bad_start = bool(r and P.start_problem(r[0], world))
        if self.route_bad_start:
            self.route_issue_en = "The route starts outside walkable land. Move the start on the drawing."
            self.route_issue_tr = "Rota yürünebilir zeminin dışında başlıyor. Başlangıcı çizim üzerinde taşı."
        raw_route = sess.path("route.json")
        if not r and raw_route.is_file():
            status = json.loads(raw_route.read_text(encoding="utf-8"))
            if status["status"] == "invalid":
                self.route_issue_en = "Draw one connected red line from the start to the goal."
                self.route_issue_tr = "Başlangıçla hedefi kesintisiz tek kırmızı çizgiyle birleştir."
        crossings = P.save_crossing_checks(sess, world, r)
        uncovered = [c for c in crossings if not c["supported"]]
        self.fix_ready = bool(uncovered or P.obstacle_repairs(sess, world))
        self.water_pending = bool(scene.get("water_needs_confirmation"))
        self.crossing_en = self.crossing_tr = ""
        if uncovered:
            if all(c["bridges"] for c in uncovered):
                self.crossing_en = "The bridge does not support the full route across the river."
                self.crossing_tr = "Köprü, rotanın nehir üzerindeki bölümünün tamamını taşımıyor."
            else:
                self.crossing_en = "The route crosses water without a supporting bridge."
                self.crossing_tr = "Rota, köprü desteği olmadan suyu kesiyor."
        self.night = world.get("time_of_day") == "night"  # R-32: a drawn moon (or a 'night' revision)
        overlay_path = P.select_overlay(sess, self.selected) if self.world_rev else sess.path("overlay.png")
        self.overlay = publish(sess.id, overlay_path)
        built = self.world_rev > 0
        groups = P.variant_groups(scene)
        self.choice_types = [g["type"] for g in groups]
        self.choice_current = {g["type"]: g["current"] for g in groups}
        self.choice_ids = {g["type"]: ", ".join(g["ids"]) for g in groups}
        self.confirm_items = [dict(id=c["id"], type_en=TYPE["en"].get(c["type"], c["type"]), type_tr=TYPE["tr"].get(c["type"], c["type"]),
                                   reason=c["reason"], changeable="1" if c["type"] in P.CHANGEABLE_TYPES and not built else "",
                                   proposal="" if c["proposal_m"] is None else f"{c['proposal_m']:.2f}")
                              for c in P.confirmations(scene)]
        self._inspect(sess, scene)

    def _inspect(self, sess, scene=None):
        if not self.selected:
            self.insp = {}; return
        scene = scene or P._scene(sess)
        if self.world_rev > 0 and P.world_name(sess) in P.STORE.list():
            scene = P.STORE.effective(P.world_name(sess))  # after the build the inspector shows the world (overrides applied)
        e = next((x for x in scene["entities"] if x["id"] == self.selected), None)
        if e is None:
            self.insp = {}; return
        prov = e.get("provenance", {})
        prov_text = "; ".join(f"{k}: {v}" for k, v in prov.items()) if isinstance(prov, dict) else str(prov)
        sugg = next((s for s in P.height_suggestions(sess) if s["house_id"] == e["id"]), None)
        self.insp = dict(id=e["id"], type_en=TYPE["en"].get(e["type"], e["type"]), type_tr=TYPE["tr"].get(e["type"], e["type"]),
                         gameplay_symbol="1" if e["type"] in P.GAMEPLAY_SYMBOLS else "0",
                         can_change_type="1" if not self.world_rev and e["type"] in P.CHANGEABLE_TYPES else "0",
                         size=" × ".join(f"{v:.1f}" for v in e["size_m"][:2]) + " m", height=f"{e['size_m'][2]:.1f} m",
                         building="1" if e["type"] in ("house", "tower") else "", yaw=f"{e.get('yaw_deg', 0):.1f}°",
                         material=e["material_type"], variant=e.get("variant", "") or "standard", provenance=prov_text or "–",
                         geo_en=geometry_text(e, "en"), geo_tr=geometry_text(e, "tr"),
                         flag=e.get("confirmation_reason", "") if e.get("needs_confirmation") else "",
                         sugg=f"{sugg['height_m']:.1f} m ('{sugg['note_text']}', {sugg['distance_m']} m)" if sugg else "",
                         movable="1" if self.world_rev and e["type"] in P.YAW_TYPES and not e["id"].startswith("placed_") else "",
                         x=f"{e['center_m'][0]:g}", y=f"{e['center_m'][1]:g}", length=f"{e['size_m'][0]:g}",
                         width=f"{e['size_m'][1]:g}", h=f"{e['size_m'][2]:g}", turn=f"{e.get('yaw_deg', 0):g}")
        self.overlay = publish(sess.id, P.select_overlay(sess, self.selected))

    def _reset_after_drawing(self):
        self.route_edit, self.route_draft = "", []
        self.demo_key = self.demo_ticket = self.map_name = self.map_job_label = ""
        self.map_checkpoint = self.map_goal = "—"
        self.map_cases = []
        self._clear_map_trace()
        self.ink_marks, self.ink_scanned = [], False
        self.editor_pull_token, self.editor_pull_rows, self.editor_pull_pending = "", [], False
        self.editor_pull_message = ""
        for k, v in dict(overlay="", entities=[], selected="", insp={}, route_info="", world_rev=0, tested_rev=0, bridge_en="", bridge_tr="",
                         crossing_en="", crossing_tr="",
                         choice_types=[], choice_current={}, choice_ids={}, confirm_items=[], render="", job="", phase="", progress=0, results_en=[], results_tr=[], plot="",
                         video="", video_note="", editor_img="", editor_note="", play_note="", rev_overlay="", rev_ops=[], rev_planned=False,
                         ambiguous=[], reshaped=[], matches_checked=False, conflicts=[], preserved=[], fix_text="", fix_call="",
                         fix_choices=[], fix_choice="", fix_before="", fix_after="", timeline_items=[],
                         water_pending=False, water_form=False, map_entities=[], undo_targets=[],
                         route_issue_en="", route_issue_tr="",
                         error="", scale_note="", view_tab="render", interp_mode="", notes_read=False,
                         revising=False, view_draw=False, notes_open=False, fixed_rev=0, example_name="", drawing_kind="",
                         verdict_en={}, verdict_tr={}, lines_en=[], lines_tr=[], gauge_k=0, gauge_n=0, all_success=False,
                         learned_fail=False, seed="", jitter="", sketch={}, sketch_before={}, fix_ready=False, fix_m="",
                         zap=False, night=False).items():
            setattr(self, k, v)

    def _bridge(self, info):
        bc = info.get("bridge_checks") or info.get("bridge_checks_after") or []
        sk = P.bridge_sketch(bc[0]) if bc else None  # R-29 to-scale sketch of the first bridge
        pc = lambda v: f"{min(100.0, max(0.0, v)):g}%"  # noqa: E731
        self.sketch = {} if sk is None else dict(
            rl=pc(sk["river_left"]), rw=pc(sk["river_width"]), dl=pc(sk["deck_left"]), dw=pc(sk["deck_width"]),
            dr=pc(sk["deck_left"] + sk["deck_width"]), bc=pc(sk["deck_left"] + sk["deck_width"] / 2),
            rc=pc(sk["river_left"] + sk["river_width"] / 2), ok="1" if sk["ok"] else "", bridge_m=f"{sk['bridge_m']:.1f}",
            river_m=f"{sk['river_m']:.1f}")
        self.bridge_en = "; ".join(f"{c['bridge']}: {c['bridge_length_m']:.1f} m bridge, {c['river_width_m']:.1f} m river — "
                                   + ("reaches both banks" if c["reaches_both_banks"] else "does not reach a bank") + " (2D precheck)" for c in bc)
        self.bridge_tr = "; ".join(f"{c['bridge']}: {c['bridge_length_m']:.1f} m köprü, {c['river_width_m']:.1f} m nehir — "
                                   + ("iki kıyıya ulaşıyor" if c["reaches_both_banks"] else "kıyıya ulaşmıyor") + " (2D ön kontrol)" for c in bc)

    def _new_world_rev(self, sess, r):
        if r.get("keep_undo", True):
            self.undo_targets = [*self.undo_targets, self.world_rev]
        self.world_rev = r["new_revision"]; self._bridge(r); self.results_en = []; self.results_tr = []; self.plot = ""
        self.render = self.editor_img = self.video = ""
        self.view_tab = "drawing"
        self.route_edit, self.route_draft = "", []
        self._clear_map_trace()
        self.editor_pull_token, self.editor_pull_rows, self.editor_pull_pending = "", [], False
        self._load_scene(sess)
        self._refresh_map_cases(sess)

    # ---------- page ----------
    @rx.event
    def load_demo_world(self):
        query = self.router.url.query_parameters
        key, ticket = query.get("preset", ""), query.get("session", "")
        if key not in Demo.KEYS or (self.demo_key == key and self.demo_ticket == ticket):
            return
        sess = P.Session()
        try:
            info = Demo.open_world(sess, key)
            self._reset_after_drawing()
            self.sid, self.demo_key, self.demo_ticket = sess.id, key, ticket
            self.world_rev, self.view_tab = info["revision"], "drawing"
            self.width_m, self.height_m = (str(v) for v in P._scene(sess)["world_size_m"])
            self.drawing = publish(sess.id, sess.path("drawing.png"))
            self.drawing_kind = "image"
            self._bridge(info)
            self._load_scene(sess)
            self._refresh(sess)
        except ValueError as exc:
            self.error = str(exc)

    @rx.event(background=True)
    async def check_editor(self):
        ok, reason = await asyncio.to_thread(P.editor_status)
        async with self:
            self.editor_ok, self.editor_reason = ok, reason

    @rx.event
    def load_examples(self):
        """R-29 example cards: small copies of the example drawings in the upload dir (the originals stay untouched)."""
        import cv2
        d = rx.get_upload_dir() / "examples"; d.mkdir(parents=True, exist_ok=True); out = []
        for i, (n, src) in enumerate(P.EXAMPLES.items()):
            dst = d / f"example_{i}.png"
            if not dst.exists():
                img = cv2.imread(str(src))
                cv2.imwrite(str(dst), cv2.resize(img, (240, round(240 * img.shape[0] / img.shape[1])), interpolation=cv2.INTER_AREA))
            out.append(dict(name=n, en=P.EXAMPLE_EN[n], path=f"examples/{dst.name}"))
        self.example_thumbs = out

    @rx.event
    def show_draw(self): self.view_draw = True; self.notes_open = False
    @rx.event
    def hide_draw(self): self.view_draw = False; self.notes_open = False
    @rx.event
    def toggle_notes(self): self.notes_open = not self.notes_open
    @rx.event
    def open_notes(self): self.notes_open = True

    @rx.event
    def start_revise(self):
        self.revising = True; self.fix_text = ""; self.fix_call = ""; self.notes_open = False
        self.rev_planned = False; self.rev_ops = []; self.ambiguous = []; self.reshaped = []; self.conflicts = []; self.preserved = []
        self.matches_checked = self.water_pending = self.water_form = False

    @rx.event
    def stop_revise(self):
        self.revising = self.notes_open = self.water_pending = self.water_form = False
    @rx.event
    def cancel_fix(self): self.fix_text = ""; self.fix_call = ""; self.notes_open = False

    @rx.event
    def set_lang(self, v: str | list[str]): self.lang = v if isinstance(v, str) else v[0]
    @rx.event
    def toggle_lang(self): self.lang = "tr" if self.lang == "en" else "en"
    @rx.event
    def set_tab(self, v: str | list[str]): self.view_tab = v if isinstance(v, str) else v[0]
    @rx.event
    def set_tester(self, v: str | list[str]): self.tester = v if isinstance(v, str) else v[0]
    @rx.event
    def set_checked(self, v: bool): self.matches_checked = bool(v)

    # ---------- 1. drawing ----------
    @rx.event
    async def upload(self, files: list[rx.UploadFile]):
        if not files:
            return
        sess = P.Session(); self.sid = sess.id
        raw = sess.path("upload" + Path(files[0].filename).suffix.lower()); raw.write_bytes(await files[0].read())
        self._use(sess, raw)
        self.drawing_kind = "upload"

    @rx.event
    def example(self, name: str):
        sess = P.Session(); self.sid = sess.id
        self._use(sess, P.EXAMPLES[name])
        self.example_name = name; self.drawing_kind = "image" if "image" in P.EXAMPLE_EN[name] else "code"

    def _use(self, sess, path):
        self._reset_after_drawing()
        try:
            out, note = P.load_drawing(sess, path)
            self.drawing = publish(sess.id, out); self.frame_note = note
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def select(self, eid: str):
        sess = self._sess(); self.selected = "" if self.selected == eid else eid
        if not self.selected:
            self.overlay = publish(sess.id, P.select_overlay(sess, "") if self.world_rev else sess.path("overlay.png"))
        self._inspect(sess)

    # ---------- 2. interpretation ----------
    @rx.event
    def set_mode(self, v: str | list[str]): self.mode = v if isinstance(v, str) else v[0]
    @rx.event
    def set_w(self, v: str): self.width_m = v
    @rx.event
    def set_h(self, v: str): self.height_m = v

    @rx.event(background=True)
    async def read_scale(self):
        async with self:
            self.busy = "gemma"; self.error = ""; sess = self._sess()
        parsed = await asyncio.to_thread(P.gemma_read, sess, sess.path("drawing.png"))
        async with self:
            self.busy = ""
            if parsed is None:
                self.error = "Gemma is not reachable (Ollama may be off). Enter the size by hand." if self.lang == "en" else \
                    "Gemma'ya ulaşılamadı (Ollama kapalı olabilir). Ölçüyü elle gir."
            else:
                wh = P.parse_scale(parsed.get("dimension_text", ""))
                self.scale_note = parsed.get("dimension_text", "") or ("no scale note found" if self.lang == "en" else "çizimde ölçü notu bulunamadı")
                if wh:
                    self.width_m, self.height_m = f"{wh[0]:g}", f"{wh[1]:g}"
            self._refresh(sess)

    @rx.event(background=True)
    async def interpret(self):
        async with self:
            self.busy = "interpret"; self.error = ""; sess = self._sess(); mode = self.mode
            self.interpretation_phase = ""
            try:
                world = [float(self.width_m.replace(",", ".")), float(self.height_m.replace(",", "."))]
            except ValueError:
                self.busy = ""; self.error = "Width and height must be numbers in meters." if self.lang == "en" else \
                    "Genişlik ve yükseklik metre cinsinden sayı olmalı."
                return
        try:
            work = asyncio.create_task(asyncio.to_thread(P.interpret, sess, sess.path("drawing.png"), world, mode))
            if mode == "hybrid":
                while not work.done():
                    await asyncio.wait({work}, timeout=1)
                    phase = await asyncio.to_thread(P.hybrid_stage, sess)
                    async with self:
                        self.interpretation_phase = phase
            await work
            async with self:
                self.world_rev = 0; self.tested_rev = 0; self.selected = ""; self.results_en = []; self.results_tr = []
                self.plot = ""; self.render = ""; self.interp_mode = mode; self._load_scene(sess)
                self.view_draw = False; self.notes_open = False; self.revising = False; self.fixed_rev = 0
        except Exception as e:
            async with self:
                self.error = f"Could not interpret the drawing: {e}" if self.lang == "en" else f"Çizim yorumlanamadı: {e}"
        async with self:
            self.busy = ""; self._refresh(sess)

    @rx.event(background=True)
    async def read_notes(self):
        async with self:
            self.busy = "notes"; self.error = ""; sess = self._sess()
        try:
            await asyncio.to_thread(P.read_height_notes, sess)
            async with self:
                self.notes_read = True
        except Exception as e:
            async with self:
                self.error = f"Notes: {type(e).__name__}: {e}"
        async with self:
            self.busy = ""; self._inspect(sess); self._refresh(sess)

    @rx.event
    def set_material(self, value: str):
        sess = self._sess(); eid = self.selected
        try:
            if self.world_rev > 0:  # after the build a material change is a manual edit (R-04), kept across revisions
                P.STORE.record_manual_edit(P.world_name(sess), eid, "material_type", value)
                sess.log("manual", f"Elle düzenleme: {eid} malzeme = {value} (yamalarda korunur)")
            else:
                P.edit_entity(sess, eid, "material_type", value)
            self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def remove(self, eid: str):
        sess = self._sess()
        try:
            P.edit_entity(sess, eid, "delete", None)
            if self.selected == eid:
                self.selected = ""
            self._load_scene(sess)
        except Exception as e:
            self.error = f"{eid}: {e}"
        self._refresh(sess)

    @rx.event
    def confirm(self, eid: str):
        sess = self._sess()
        try:
            P.confirm_entity(sess, eid); self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def extend(self, eid: str):  # R-20: 'extend to reach both banks', the user's choice
        sess = self._sess()
        try:
            P.extend_bridge(sess, eid); self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def change_type(self, eid: str, typ: str):
        sess = self._sess()
        try:
            new_id = P.change_type(sess, eid, typ); self.selected = new_id; self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def choose(self, typ: str, variant: str):
        sess = self._sess()
        try:
            P.set_variant(sess, typ, variant, built=self.world_rev > 0); self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def choose_asset_kit(self, key: str):
        if self.world_rev or self.busy:
            return
        sess = self._sess()
        try:
            P.apply_asset_kit(sess, key)
            self._load_scene(sess)
            self.error = ""
        except ValueError as error:
            self.error = str(error)
        self._refresh(sess)

    @rx.event
    def confirm_height(self):
        sess = self._sess()
        try:
            P.confirm_height(sess, self.selected); self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    # ---------- 3. world ----------
    @rx.event
    def edit_route(self, mode: str):
        self.route_edit, self.route_draft = mode, []
        self.view_tab = "drawing"
        self.error = ""

    @rx.event
    def scan_ink_marks(self):
        try:
            proposals = P.gameplay_ink_candidates(self._sess())
            self.ink_marks = [dict(kind=mark['kind'], u=str(mark['u']), v=str(mark['v']),
                                   label=f"{100*mark['u']:.0f}% × {100*mark['v']:.0f}%") for mark in proposals]
            self.ink_scanned, self.error = True, ''
        except ValueError as error:
            self.error = str(error)

    @rx.event
    def preview_ink_mark(self, u: str, v: str, kind: str):
        if self.world_rev or not any(mark['kind'] == kind and mark['u'] == u and mark['v'] == v for mark in self.ink_marks):
            return
        self.route_edit = kind
        self.route_draft = [[float(u), float(v)]]
        self.error = ''

    @rx.event
    def route_point(self, data: dict):
        if self.route_edit not in ("map-test", "redraw", "start", "move-symbol", *P.GAMEPLAY_SYMBOLS) or len(self.route_draft) >= 500:
            return
        try:
            point = [float(data[k]) for k in ("u", "v")]
        except (TypeError, KeyError, ValueError):
            return
        if all(0 <= value <= 1 for value in point):
            self.route_draft = [*self.route_draft, point] if self.route_edit in ("redraw", "map-test") else [point]

    @rx.event
    def save_route(self):
        sess = self._sess()
        try:
            if self.route_edit in ('start', 'redraw'):
                result = P.correct_route(sess, self.route_edit, self.route_draft, self.world_rev)
            else:
                result = P.edit_gameplay_symbol(sess, self.route_edit, self.selected, self.route_draft, self.world_rev)
            if result:
                self._new_world_rev(sess, result)
            else:
                self._load_scene(sess)
            if len(self.route_draft) == 1:
                u, v = self.route_draft[0]
                self.ink_marks = [mark for mark in self.ink_marks if not (mark['kind'] == self.route_edit and
                                  abs(float(mark['u'])-u) < .00001 and abs(float(mark['v'])-v) < .00001)]
            self.route_edit, self.route_draft, self.error = "", [], ""
        except ValueError as error:
            self.error = str(error)
        self._refresh(sess)

    @rx.event
    def remove_gameplay_symbol(self):
        sess = self._sess()
        try:
            result = P.edit_gameplay_symbol(sess, 'delete-symbol', self.selected, [], self.world_rev)
            self.selected = ''
            if result:
                self._new_world_rev(sess, result)
            else:
                self._load_scene(sess)
            self.error = ''
        except ValueError as error:
            self.error = str(error)
        self._refresh(sess)

    @rx.event
    def show_water_form(self):
        self.water_form = True

    @rx.event
    def answer_water(self, data: dict):
        sess = self._sess()
        try:
            geometry = [float(str(data[k]).replace(",", ".")) for k in ("top_x", "bottom_x", "width")] if data else None
            if self.revising:
                P.confirm_revision_water(sess, geometry)
                self._show_revision_plan(sess)
            else:
                P.confirm_water(sess, geometry)
                self._load_scene(sess)
            self.water_form = False
            self.error = ""
        except (KeyError, ValueError) as exc:
            self.error = str(exc)
        self._refresh(sess)

    @rx.event
    def build_world(self):
        sess = self._sess()
        try:
            info = P.create_world(sess); self.world_rev = info["revision"]; self.tested_rev = 0; self._bridge(info)
            self.results_en = []; self.results_tr = []; self.plot = ""; self.render = ""; self.editor_img = ""
            self.notes_open = False; self.undo_targets = []
            self._load_scene(sess)
            self.zap = True
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    def _move(self, eid, data):
        sess = self._sess()
        try:
            result = P.transform_entity(sess, eid, data, self.world_rev)
            if result["applied"]:
                self.selected = eid
                self._new_world_rev(sess, result)
            self.error = "" if result["applied"] or result["no_change"] else result.get("reason", "")
        except (ValueError, KeyError) as exc:
            self.error = str(exc)
            self._load_scene(sess)
        self._refresh(sess)

    @rx.event
    def edit_transform(self, data: dict):
        values = {k: str(v).replace(",", ".") for k, v in data.items()}
        self._move(self.selected, values)

    @rx.event
    def drop_entity(self, data: dict):
        sess = self._sess()
        try:
            world = P.STORE.effective(P.world_name(sess))
            width, height = world["world_size_m"]
            self._move(data["id"], {"x": round(float(data["u"]) * width, 3), "y": round(float(data["v"]) * height, 3)})
        except (ValueError, KeyError) as exc:
            self.error = str(exc)

    @rx.event
    def undo_world(self):
        if not self.undo_targets:
            return
        sess = self._sess()
        try:
            result = P.undo_revision(sess, self.world_rev, self.undo_targets[-1])
            self.undo_targets = self.undo_targets[:-1]
            self._new_world_rev(sess, {**result, "keep_undo": False})
            self.error = ""
        except ValueError as exc:
            self.error = str(exc)
        self._refresh(sess)

    @rx.event(background=True)
    async def do_render(self):
        async with self:
            self.busy = "render"; self.error = ""; sess = self._sess(); label = f"r{self.world_rev}_{int(time.time())}"
        try:
            png = await asyncio.to_thread(P.render, sess, label)
            async with self:
                self.render = publish(sess.id, png); self.view_tab = "render"
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    @rx.event(background=True)
    async def editor_show(self):
        async with self:
            self.busy = "editor"; self.error = ""; sess = self._sess()
        ok, reason = await asyncio.to_thread(P.editor_status)
        if not ok:
            async with self:
                self.editor_ok, self.editor_reason, self.busy = False, reason, ""
            return
        try:
            png, r, cap = await asyncio.to_thread(P.editor_show, sess)
            s = r.get("summary") or {}
            async with self:
                self.editor_img = publish(sess.id, png); self.view_tab = "editor"
                self.editor_note = (f"r{r.get('scene_revision')} · verified={r['verified']} · {len(r['missing'])} missing, {len(r['extra'])} extra · "
                                    f"sync {r['wall_s']} s · sha256 {cap['sha256'][:12]}")
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    @rx.event(background=True)
    async def editor_pull(self, mode: str, on_conflict: str = 'fail'):
        async with self:
            self.busy = 'editor-pull'
            self.error = self.editor_pull_message = ''
            sess, token = self._sess(), self.editor_pull_token
        try:
            result = await asyncio.to_thread(P.editor_transforms, sess, mode, token, on_conflict)
            async with self:
                patch = result.get('patch', {})
                if result.get('error'):
                    self.editor_pull_token, self.editor_pull_rows, self.editor_pull_pending = '', [], False
                    self.error = result.get('message', result['error'])
                elif patch.get('applied'):
                    self._new_world_rev(sess, patch)
                    self.editor_pull_message = f"Editor → r{patch['new_revision']}"
                else:
                    self.editor_pull_rows = [f"{e['id']} · {field}: {change['before']} → {change['after']}"
                                             for e in patch.get('updated', []) for field, change in e['changes'].items()]
                    self.editor_pull_rows.extend(f"{item['id']} · {item['reason']}" for item in result['skipped'])
                    self.editor_pull_token = result['preview_token']
                    self.editor_pull_conflict = bool(patch.get('conflicts'))
                    self.editor_pull_pending = bool(result['operations']) and not patch.get('contract_error')
                    if patch.get('reason'):
                        self.editor_pull_message = patch['reason']
                    if not result['operations']:
                        self.editor_pull_message = 'Aktarılacak dönüşüm yok.' if self.lang == 'tr' else 'No transforms to import.'
        except (OSError, ValueError) as error:
            async with self:
                self.error = str(error)
        finally:
            async with self:
                self.busy = ''; self._refresh(sess)

    @rx.event
    def cancel_editor_pull(self):
        self.editor_pull_token, self.editor_pull_rows, self.editor_pull_pending = "", [], False
        self.editor_pull_message = ""

    @rx.event
    def export_scene(self):
        name, data = P.export_scene(self._sess())
        return rx.download(data=json.dumps(data, ensure_ascii=False, indent=2), mime_type='application/json', filename=name)

    @rx.event
    def play(self):
        sess = self._sess()
        try:
            pid = P.play_world(sess)
            self.play_note = f"pid {pid}"
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def race(self):
        sess = self._sess()
        try:
            pid = P.race_world(sess)
            self.play_note = f"pid {pid}"
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def roof_stone(self):
        sess = self._sess()
        try:
            P.manual_edit(sess, "house_1", "stone"); self._inspect(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    # ---------- 4. playtest ----------
    @rx.event
    def export_playtest(self):
        try:
            bundle = P.export_current_playtest(self._sess())
        except (OSError, ValueError, KeyError) as error:
            self.error = str(error)
            return
        self.error = ""
        return rx.download(data=json.dumps(bundle, allow_nan=False, indent=2), mime_type="application/json",
                           filename=f"{bundle['world']}-r{bundle['revision']}-playtest.json")

    def _clear_map_trace(self):
        self.map_case_id = self.map_trace = ""
        self.map_runs, self.map_repair, self.map_run_index = [], {}, 0

    @rx.event
    def edit_map_test(self, mode: str):
        self.error = ""
        self._clear_map_trace()
        self.route_edit, self.route_draft, self.view_tab = mode, [], "drawing"

    @rx.event
    def name_map_test(self, value: str):
        self.map_name = value

    @rx.event
    def choose_map_checkpoint(self, value: str):
        self.map_checkpoint = value

    @rx.event
    def choose_map_goal(self, value: str):
        self.map_goal = value

    @rx.event
    def save_map_test(self):
        sess = self._sess()
        try:
            scene = P.STORE.effective(P.world_name(sess))
            w, h = scene["world_size_m"]
            route = [[round(u * w, 3), round(v * h, 3)] for u, v in self.route_draft]
            MapTests.save(sess, self.world_rev, self.map_name, route,
                          "" if self.map_checkpoint == "—" else self.map_checkpoint,
                          "" if self.map_goal == "—" else self.map_goal)
            self.route_edit, self.route_draft, self.map_name, self.error = "", [], "", ""
            self.map_checkpoint = self.map_goal = "—"
            self._refresh_map_cases(sess)
        except ValueError as exc:
            self.error = str(exc)

    def _show_map_result(self, session, test_id, index=-1):
        result = MapTests.result_for(session, test_id, self.world_rev)["result"]
        rows = result["results"]
        if index < 0:
            index = next((i for i, r in enumerate(rows) if not r["success"]), 0)
        self.map_case_id, self.map_run_index = test_id, index
        self.map_runs = [dict(value=str(i), label=(f"{'PPO' if r['controller'] == 'ppo_jump' else 'Reactive'} "
                         f"{r['run'] + 1} · {r['result'].replace('_', ' ')}")) for i, r in enumerate(rows)]
        image = MapTests.trace_image(session, self.world_rev, result, index, self.map_repair or None)
        self.map_trace = publish(session.id, image)

    @rx.event
    def open_map_result(self, test_id: str):
        try:
            self.error = ""
            self.route_edit, self.route_draft, self.map_repair = "", [], {}
            self._show_map_result(self._sess(), test_id)
        except ValueError as exc:
            self.error = str(exc)

    @rx.event
    def open_map_run(self, index: str):
        if self.map_case_id and index.isdecimal() and int(index) < len(self.map_runs):
            self._show_map_result(self._sess(), self.map_case_id, int(index))

    @rx.event
    def close_map_result(self):
        self._clear_map_trace()

    @rx.event(background=True)
    async def run_map_suite(self, selected: str):
        async with self:
            if self.busy:
                return
            self.error, self.busy, self.phase, self.progress = "", "map-suite", "", 0
            self._clear_map_trace()
            sess, revision = self._sess(), self.world_rev
            definitions = [r for r in MapTests.definitions(sess) if not selected or r["id"] == selected]
        errors = []
        try:
            for test in definitions:
                try:
                    async with self:
                        self.map_job_label = test["name"]
                    job = await asyncio.to_thread(MapTests.start, sess, revision, test["id"])
                    print(f"Map test r{revision} {test['name']} · {job}", flush=True)
                    previous = None
                    while True:
                        status = await asyncio.to_thread(P.playtest_status, job)
                        phase = status["phase"]
                        total = status.get("trials", 2 * len(test["run_plan"]))
                        trial = total if phase in ("finishing", "completed") else status.get("trial", 0)
                        progress_note = f"{phase} · {trial}/{total} · {status.get('elapsed_s', 0):.0f}s"
                        async with self:
                            self.phase = progress_note
                            self.progress = 100 if phase == "completed" else int(100 * max(0, trial - 1) / total)
                        current = (phase, trial)
                        if current != previous:
                            print(f"r{revision} {test['name']} · {progress_note}", flush=True)
                            previous = current
                        if phase in MapTests.TERMINAL:
                            break
                        await asyncio.sleep(.8)
                    if phase != "completed":
                        errors.append(f"{test['name']} · {status.get('message', phase)}")
                    async with self:
                        self._refresh_map_cases(sess)
                except ValueError as exc:
                    errors.append(str(exc))
        finally:
            async with self:
                self.error = "\n".join(errors)
                self.busy = self.map_job_label = ""
                self._refresh_map_cases(sess)

    @rx.event
    def preview_map_repair(self, test_id: str):
        try:
            self.error = ""
            self.map_repair = MapTests.repair(self._sess(), test_id, self.world_rev)
            self._show_map_result(self._sess(), test_id)
        except ValueError as exc:
            self.error = str(exc)

    @rx.event
    def approve_map_repair(self):
        if self.busy or not self.map_repair:
            return
        sess = self._sess()
        try:
            test_id = self.map_repair["test_id"]
            change = MapTests.apply_repair(sess, self.map_repair)
            self._new_world_rev(sess, change)
            return S.run_map_suite(test_id)
        except ValueError as exc:
            self.error = str(exc)

    @rx.event(background=True)
    async def playtest(self):
        async with self:
            self.busy = "playtest"; self.error = ""; self.results_en = []; self.results_tr = []; self.plot = ""; sess = self._sess()
            self.zap = False
            rev = self.world_rev
            try:
                self.job = P.start_playtest(sess, controller=self.tester)
            except Exception as e:
                self.error = str(e); self.busy = ""; return
            job = self.job
        while True:
            await asyncio.sleep(1.5)
            st = await asyncio.to_thread(P.playtest_status, job)
            async with self:
                self.phase = st["phase"]; self.progress = int(100 * float(st.get("progress") or 0))
            if st["phase"] in ("completed", "failed", "cancelled"):
                break
        async with self:
            if st["phase"] == "completed":
                self.results_en = P.playtest_cards(st["result"], "en"); self.results_tr = P.playtest_cards(st["result"], "tr")
                self.plot = publish(sess.id, st["files"]["plot"]); self.tested_rev = rev
                P.record_timeline(sess, rev, job, st["result"])
                if st["result"].get("summary"):  # R-29 bubble sentence, crossing meter and k/N lines
                    scene = P.STORE.effective(P.world_name(sess))
                    self.fix_ready = bool(self.crossing_en or P.obstacle_repairs(sess, scene))
                    entities = scene["entities"]
                    v_en, v_tr = P.playtest_verdict(st["result"], entities, "en"), P.playtest_verdict(st["result"], entities, "tr")
                    self.verdict_en = dict(lead=v_en["lead"], sentence=v_en["sentence"])
                    self.verdict_tr = dict(lead=v_tr["lead"], sentence=v_tr["sentence"])
                    self.lines_en = [dict(label=x["label"], kn=x["kn"], cls=x["cls"]) for x in v_en["lines"]]
                    self.lines_tr = [dict(label=x["label"], kn=x["kn"], cls=x["cls"]) for x in v_tr["lines"]]
                    self.gauge_k, self.gauge_n = v_en["k"], v_en["n"]
                    self.all_success, self.learned_fail = v_en["all_success"], v_en["learned_fail"]
                    self.seed = str(v_en["seed"]); self.jitter = f"{v_en['jitter_m']:g}" if v_en["jitter_m"] is not None else "–"
                self.view_tab = "plot"; self.notes_open = False  # the recorded movement with the red X fall points
            else:
                self.error = st.get("message", "playtest failed")
            self.busy = ""; self._refresh(sess)

    @rx.event(background=True)
    async def record_video(self):
        async with self:
            self.busy = "video"; self.error = ""; sess = self._sess()
        try:
            mp4, info = await asyncio.to_thread(P.record_video, sess)
            async with self:
                self.video = publish(sess.id, mp4); self.view_tab = "video"
                self.video_note = (f"r{info.get('revision')} · PPO · {info.get('result')} · {info.get('simulation_s')} s sim · "
                                   f"{info.get('frames')} frames · one run (seed 0)")
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    # ---------- 5. revision ----------
    @rx.event
    async def upload_rev(self, files: list[rx.UploadFile]):
        if not files:
            return
        sess = self._sess(); raw = sess.path("rev_upload" + Path(files[0].filename).suffix.lower()); raw.write_bytes(await files[0].read())
        return S.plan(str(raw))

    @rx.event
    def plan_example(self, name: str):
        return S.plan(str(P.REV_EXAMPLES[name]))

    @rx.event
    def plan_demo_redraw(self):
        sess = self._sess()
        try:
            self.error = ""
            self.matches_checked = False
            Demo.plan_redraw(sess, self.world_rev)
            self._show_revision_plan(sess)
        except ValueError as exc:
            self.error = str(exc)

    @rx.event(background=True)
    async def plan(self, path: str):
        async with self:
            self.busy = "revision"; self.error = ""; sess = self._sess(); world = [float(self.width_m), float(self.height_m)]; mode = self.mode
            self.matches_checked = False
        try:
            await asyncio.to_thread(P.plan_revision, sess, path, world, mode)
            async with self:
                self._show_revision_plan(sess)
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    def _show_revision_plan(self, sess):
        plan = P.revision_plan(sess)
        self.rev_ops = [self._op_text(o) for o in plan["ops"]]
        self.rev_planned = True
        self.water_pending = plan.get("water_pending", False)
        self.ambiguous = [dict(new=m["new_extraction_id"], old=m["old_id"], cost=f"{m['cost']:.2f}",
                               margin="–" if m["margin"] is None else f"{m['margin']:.2f}") for m in plan["ambiguous"]]
        self.reshaped = [dict(new=m["new_extraction_id"], old=m["old_id"], change=m["shape_change"]) for m in plan.get("reshaped", [])]
        self.conflicts = [f"{c['entity']}.{c['property']}: {c['user_value']} → {c['patch_value']}" for c in plan["conflicts"]]
        self.preserved = [f"{eid}.{p} ({src})" for eid, props in plan["preserved"].items() for p, src in props.items()]
        self.rev_overlay = publish(sess.id, sess.path("revision_overlay.png"))

    @staticmethod
    def _op_text(o):
        if o["op"] == "world":
            return " · ".join(f"{key} → {len(value)} points" if key == "route_m" else f"{key} → {value}"
                              for key, value in o["set"].items())
        if o["op"] == "update":
            return f"{o['id']}: " + ", ".join(f"{k} → {json.dumps(v) if len(json.dumps(v)) < 60 else '…'}" for k, v in o["set"].items())
        return f"{o['op']}: {o.get('id') or o['entity']['id']}"

    def _apply(self, on_conflict):
        sess = self._sess()
        try:
            r = P.apply_revision(sess, on_conflict)
        except ValueError as exc:
            self.error = str(exc)
            return
        if r["applied"]:
            self._new_world_rev(sess, r); self.rev_planned = False; self.rev_ops = []; self.ambiguous = []; self.reshaped = []; self.conflicts = []
            self.revising = False; self.notes_open = False
        elif r.get("no_change"):  # nothing to patch: the world and the user's choices stay as they are
            self.rev_planned = False; self.rev_ops = []; self.ambiguous = []; self.reshaped = []; self.conflicts = []
            self.revising = False; self.notes_open = False
        else:
            self.error = r.get("reason") or "patch not applied"
        self._refresh(sess)
        if r["applied"] and self.map_cases:
            return S.run_map_suite("")

    @rx.event
    def apply_rev(self): return self._apply("fail")
    @rx.event
    def apply_rev_keep(self): return self._apply("keep_user")

    @rx.event
    def apply_rev_take(self): return self._apply("take_patch")

    @rx.event
    def suggest_fix(self):
        sess = self._sess()
        titles = {
            "align": ("Extend and align the bridge", "Köprüyü uzat ve hizala"),
            "reroute": ("Use the existing bridge", "Rotayı mevcut köprüye bağla"),
            "add": ("Add a bridge here", "Bu noktaya köprü ekle"),
        }
        self.fix_choices = []
        for c in P.preview_crossing_repairs(sess):
            entity = c.get("bridge") or c["entity"]
            en, tr = titles.get(c["kind"], (f"Move {entity} off the route", f"{entity} kayasını rotadan çıkar"))
            length = c["bridge_length_m"]
            self.fix_choices.append(dict(kind=c["kind"], en=en, tr=tr, bridge=entity, length=f"{length:.1f}" if length else "",
                                         original=publish(sess.id, sess.path(c["original"])), preview=publish(sess.id, sess.path(c["preview"])),
                                         call=P.mcp_fix_call(sess, c["operations"])))
        self.fix_choice = self.fix_before = self.fix_after = self.fix_call = ""
        self.fix_text = "No applicable route repair." if self.lang == "en" else "Rota için uygulanabilir bir öneri bulunamadı."
        if self.fix_choices:
            self._choose_fix(self.fix_choices[0])
        self.notes_open = False

    def _choose_fix(self, option):
        self.fix_choice = option["kind"]
        self.fix_text = option[self.lang]
        self.fix_before, self.fix_after = option["original"], option["preview"]
        self.fix_call, self.fix_m = option["call"], option["length"]

    @rx.event
    def choose_fix(self, kind: str):
        option = next((c for c in self.fix_choices if c["kind"] == kind), None)
        if option:
            self._choose_fix(option)

    @rx.event
    def apply_fix(self):
        sess = self._sess()
        if not self.fix_choice:
            return
        try:
            r = P.apply_crossing_repair(sess, self.fix_choice)
        except ValueError as exc:
            self.error = str(exc)
            return
        if r["applied"]:
            before = dict(self.sketch)
            self._new_world_rev(sess, r)
            self.fix_text = self.fix_call = self.fix_choice = ""
            self.sketch_before, self.fixed_rev = before, self.world_rev
        else:
            self.error = r.get("reason") or "The route repair could not be applied."
        self.notes_open = False
        self._refresh(sess)

    @rx.event
    def open_zoom(self, path: str): self.zoom = path
    @rx.event
    def close_zoom(self): self.zoom = ""


# ---------------- UI ----------------
# R-29 "monster lab" (concept M, docs/design/ui_concepts_r29/m_*.png): a copper pipe with four step bulbs, the big monster
# on the left whose body parts are the technologies (lit by real results, S.tags), one screen at a time on the right with
# the monster's speech bubble, one primary action and the closed "Lab notes" expander that holds every detail.
# Shared look in assets/lab/lab.css (also used by the recorded demo); Studio layout in assets/studio.css.
MONSTER_SVG = (Path(__file__).resolve().parents[1] / "assets/lab/monster.svg").read_text(encoding="utf-8")
BULBS = (("bulb_draw", "bulb-draw"), ("bulb_life", "bulb-life"), ("bulb_test", "bulb-test"), ("bulb_fix", "bulb-fix"))
TAGS = (("brain", 256, 8), ("eyes", 0, 212), ("heart", 232, 378), ("hand", 0, 654), ("arms", 290, 578), ("legs", 266, 694))
TAG_TIPS = dict(hand=("part_hand",), eyes=("part_cv",), brain=("part_gemma", "part_sam"), heart=("part_unreal",), legs=("part_ppo",),
                arms=("part_mcp",))
IMAGES = {"image/*": [".png", ".jpg", ".jpeg", ".webp"]}


def L(key):
    """The visible label for the current language."""
    return rx.cond(S.lang == "tr", T["tr"][key], T["en"][key])


def LV(item, en="en", tr="tr"):
    return rx.cond(S.lang == "tr", item[tr], item[en])


def tip(lang, k):
    return " ".join(T[lang][x] for x in TAG_TIPS[k]) + T[lang]["part_legend"]


def ex_label(n):
    """Example card text: (EN name, EN detail, TR name, TR detail); the full EXAMPLE_EN / key stays the accessible name."""
    en_name, _, en_det = P.EXAMPLE_EN[n].partition(" (")
    tr_name, _, tr_det = n.partition(" (")
    en_det, tr_det = en_det.rstrip(")"), tr_det.rstrip(")")
    if "image" in P.EXAMPLE_EN[n]:
        tr_det = "görüntü üretimiyle yapıldı"
    elif "kodla" not in tr_det:
        tr_det += "; kodla çizildi"
    return en_name, en_det, tr_name, tr_det


# ----- small parts -----
def bolt_img():
    return rx.image(src="/lab/bolt.svg", alt="", class_name="bolt")


def primary(label, handler, key, disabled=None, bolt=True, **kw):
    """The one primary action of a screen (lab.css .primary); spinner + 'working…' while its step runs."""
    face = rx.fragment(bolt_img(), rx.el.span(label)) if bolt else rx.el.span(label)
    return rx.el.button(rx.cond(S.busy == key, rx.fragment(rx.spinner(size="3"), rx.el.span(L("working"))), face),
                        on_click=handler, disabled=(S.busy != "") if disabled is None else disabled, class_name="primary", **kw)


def hint(key):
    return rx.el.span(L(key), class_name="hint")


def textlink(label, handler, **kw):
    return rx.el.button(label, on_click=handler, class_name="textlink", **kw)


def figure(path, caption, max_h="420px"):
    return rx.cond(path != "", rx.vstack(
        rx.box(rx.image(src=rx.get_upload_url(path), max_height=max_h, object_fit="contain", width="100%"), class_name="figure",
               on_click=S.open_zoom(path)),
        rx.text(caption, size="1", color="var(--muted)"), spacing="1", width="100%"))


def busy_btn(label, handler, key, disabled=None, **kw):
    return rx.button(rx.cond(S.busy == key, rx.hstack(rx.spinner(size="2"), rx.text(L("working"))), rx.text(label)),
                     on_click=handler, disabled=S.busy != "" if disabled is None else disabled, **kw)


def media(path, caption):
    """The big world view in the brass frame (click = zoom)."""
    return rx.box(rx.box(rx.image(src=rx.get_upload_url(path), alt="", on_click=S.open_zoom(path)), class_name="media-frame"),
                  rx.el.p(caption, class_name="caption"), class_name="media")


def scene_map(caption):
    def marker(entity):
        return rx.el.button(
            class_name=rx.cond(S.selected == entity["id"], "scene-marker selected", "scene-marker"),
            style={"left": entity["x"], "top": entity["y"]}, type="button", title=entity["id"],
            on_click=[S.select(entity["id"]), S.open_notes],
            custom_attrs={"data-entity": entity["id"], "data-movable": entity["movable"], "aria-label": entity["id"]})

    return rx.box(
        rx.box(
            rx.box(rx.image(src=rx.get_upload_url(S.overlay), alt="Sketch and entity overlay",
                            on_click=S.open_zoom(S.overlay), custom_attrs={"draggable": "false"}),
                   rx.foreach(S.map_entities, marker),
                   rx.el.form(rx.el.input(type="hidden", name="id"), rx.el.input(type="hidden", name="u"),
                              rx.el.input(type="hidden", name="v"), on_submit=S.drop_entity,
                              custom_attrs={"data-scene-drop": "1"}, hidden=True),
                   rx.foreach(S.route_draft, lambda p: rx.el.span(class_name="route-draft-point",
                              style={"left": f"{p[0] * 100}%", "top": f"{p[1] * 100}%"})),
                   rx.el.form(rx.el.input(type="hidden", name="u"), rx.el.input(type="hidden", name="v"),
                              on_submit=S.route_point, custom_attrs={"data-route-click": "1"}, hidden=True),
                   class_name="scene-map", custom_attrs={"data-scene-map": "1", "data-route-edit": S.route_edit}),
            class_name="media-frame"),
        rx.el.p(caption, class_name="caption"), class_name="media")


def transform_controls(i):
    def field(name, label, value, minimum=None, maximum=None):
        return rx.el.label(label, rx.input(name=name, type="number", step="any", default_value=value,
                                           min=minimum, max=maximum, required=True, size="1"), class_name="transform-field")

    return rx.cond(i["movable"] == "1",
                   rx.form(
                       rx.grid(field("x", "X (m)", i["x"]), field("y", "Y (m)", i["y"]),
                               field("yaw", rx.cond(S.lang == "tr", "Açı (°)", "Yaw (°)"), i["turn"], -180, 180),
                               field("length", rx.cond(S.lang == "tr", "Uzunluk (m)", "Length (m)"), i["length"], .01),
                               field("width", rx.cond(S.lang == "tr", "Genişlik (m)", "Width (m)"), i["width"], .01),
                               field("height", rx.cond(S.lang == "tr", "Yükseklik (m)", "Height (m)"), i["h"], .01),
                               columns="3", gap="2"),
                       rx.button(rx.cond(S.lang == "tr", "Konum ve boyutu uygula", "Apply transform"),
                                 type="submit", size="1", margin_top="2", disabled=S.busy != ""),
                       on_submit=S.edit_transform, key=i["id"] + "-" + S.world_rev.to(str), id="transform-form"))


def sketch_box(sk):
    """To-scale bridge sketch (lab.css .bridge-sketch): river and deck in % of the span, ✗ / ● at both deck ends."""
    ok = sk["ok"] == "1"
    end = lambda pos: rx.el.span(rx.cond(ok, "●", "✗"), class_name=rx.cond(ok, "end good", "end bad"), style={"left": pos})  # noqa: E731
    return rx.box(rx.box(class_name="land"), rx.box(class_name="river", style={"left": sk["rl"], "width": sk["rw"]}),
                  rx.box(class_name="deck", style={"left": sk["dl"], "width": sk["dw"]}), end(sk["dl"]), end(sk["dr"]),
                  rx.el.span(L("bridge_word"), " ", sk["bridge_m"], " m", class_name="blabel", style={"left": sk["bc"]}),
                  rx.el.span(L("river_word"), " ", sk["river_m"], " m", class_name="rlabel", style={"left": sk["rc"]}),
                  class_name="bridge-sketch")


def gauge():
    """C's crossing meter: dial + needle at k/N of the learned tester, the number as text under it."""
    tr = S.lang == "tr"
    return rx.box(
        rx.box(L("gauge_title"), class_name="gtitle"),
        rx.box(rx.image(src="/lab/gauge_dial.svg", alt="", class_name="dial"), rx.box(class_name="needle", style={"transform": S.needle_rot}),
               class_name="dialbox"),
        rx.box(rx.cond(tr, rx.fragment(S.gauge_n, " koşudan ", S.gauge_k), rx.fragment(S.gauge_k, " of ", S.gauge_n)), class_name="gnum"),
        rx.box(rx.cond(tr, rx.fragment(S.gauge_n, " koşudan ", S.gauge_k, " · seed ", S.seed, " · yalnız bu dünya ve rota"),
                       rx.fragment(S.gauge_k, " of ", S.gauge_n, " runs · seed ", S.seed, " · this world and route only")), class_name="gcap"),
        class_name=rx.cond(S.learned_fail, "gauge", "gauge ok"), id="gauge", custom_attrs={"data-k": S.gauge_k, "data-n": S.gauge_n})


def kn_lines():
    row = lambda x: rx.fragment(rx.el.span(x["kn"], class_name="num " + x["cls"]), rx.el.span(x["label"]))  # noqa: E731
    return rx.box(rx.cond(S.lang == "tr", rx.foreach(S.lines_tr, row), rx.foreach(S.lines_en, row)), class_name="kn", id="kn")


# ----- header: copper pipe with four bulbs -----
def bulb(i):
    key, bid = BULBS[i]
    cls = rx.cond(S.stage > i, "bulb done", rx.cond(S.stage == i, "bulb now", "bulb todo"))

    def inner():
        return [rx.el.span(rx.cond(S.stage > i, "✓", str(i + 1)), class_name="glass"), rx.el.span(L(key), class_name="lbl")]
    if i == 0:  # "pick another drawing" once a drawing is interpreted
        can = (S.overlay != "") & ~S.view_draw
        return rx.cond(can, rx.el.button(*inner(), class_name=cls, id=bid, on_click=S.show_draw), rx.el.div(*inner(), class_name=cls, id=bid))
    can = S.view_draw & (S.base_stage == i)  # back from "pick another drawing" to the current world
    return rx.cond(can, rx.el.button(*inner(), class_name=cls, id=bid, on_click=S.hide_draw), rx.el.div(*inner(), class_name=cls, id=bid))


def header():
    return rx.box(
        rx.box(rx.image(src="/lab/head.svg", alt="", class_name="head"),
               rx.box(rx.el.h1("Sketch World", class_name="apptitle"), rx.el.p(L("tagline"), class_name="tagline")), class_name="brand"),
        rx.box(rx.box(class_name="wire"), *[bulb(i) for i in range(4)], class_name="rail", id="bulbs"),
        rx.segmented_control.root(rx.segmented_control.item("EN", value="en"), rx.segmented_control.item("TR", value="tr"),
                                  value=S.lang, on_change=S.set_lang, size="2", id="lang", class_name="langswitch"),
        class_name="lab-head")


# ----- left: the monster, its parts are the technologies -----
def ptag(k, x, y):
    return rx.tooltip(rx.box(rx.el.i(), rx.box(rx.el.b(L("tn_" + k)), rx.el.span(L("tt_" + k))), class_name="ptag " + S.tags[k],
                             id="part-" + k, style={"left": f"{x}px", "top": f"{y}px"}),
                      content=rx.cond(S.lang == "tr", tip("tr", k), tip("en", k)))


def left():
    return rx.el.aside(rx.box(rx.html(MONSTER_SVG), *[ptag(*t) for t in TAGS], class_name=S.monster_cls, id="monster"), class_name="m-left")


# ----- the monster's speech bubble -----
def lead(key):
    return rx.fragment(rx.el.span(L(key), class_name="lead"), " ")


def bubble():
    tr = S.lang == "tr"
    verdict = rx.cond(S.all_success,
                      rx.fragment(bolt_img(), rx.el.span(rx.cond(tr, S.verdict_tr["lead"], S.verdict_en["lead"]), class_name="lead alive"), " "),
                      rx.fragment(rx.el.span(rx.cond(tr, S.verdict_tr["lead"], S.verdict_en["lead"]), class_name="lead"), " "))
    body = rx.match(
        S.screen,
        ("life", rx.fragment(lead("b_life_lead"), rx.el.span(S.entities.length(), rx.cond(S.route_info != "0", L("b_life_a"), L("b_life_noroute"))))),
        ("test", rx.cond(S.stage == 3,
                         rx.fragment(lead("b_fixed_lead"), rx.el.span(L("b_fixed_a"), S.world_rev, L("b_fixed_b"))),
                         rx.fragment(rx.cond(S.zap, rx.fragment(rx.el.span(L("b_alive"), class_name="lead alive", id="alive"), " "), lead("b_test_lead")),
                                     rx.el.span(L("b_test_a"), S.world_rev, L("b_test_b"))))),
        ("result", rx.fragment(verdict, rx.el.span(rx.cond(tr, S.verdict_tr["sentence"], S.verdict_en["sentence"])))),
        ("fix", rx.fragment(lead("b_fix_lead"), rx.el.span(S.fix_text))),
        ("revise", rx.fragment(lead("b_rev_lead"), rx.el.span(L("b_rev")))),
        rx.fragment(lead("b_draw_lead"), rx.el.span(L("b_draw"))))
    return rx.box(body, class_name=rx.cond(S.zap & (S.screen == "test"), "bubble zapped",  # R-32: "It's alive!" keeps one screen
                                           rx.match(S.mood, ("worried", "bubble fail"), ("happy", "bubble ok"), "bubble")), id="bubble")


# ----- action row + Lab notes -----
def action(*children, summary):
    toggle = rx.el.button(rx.el.span("▸", class_name="chev"), rx.el.span(summary), class_name="toggle", id="lab-notes-toggle",
                          on_click=S.toggle_notes,
                          custom_attrs={"aria-expanded": rx.cond(S.notes_open, "true", "false"), "aria-controls": "lab-notes-body"})
    return rx.box(*children, rx.box(toggle, class_name="labnotes"), class_name="m-action", id="action")


def notes(*children):
    return rx.cond(S.notes_open, rx.box(*children, class_name="labnotes-body", id="lab-notes-body"))


def section(title_key, *children, class_name="nsec", **kw):
    return rx.box(rx.el.h4(L(title_key)), *children, class_name=class_name, **kw)


def entity_row(e):
    return rx.hstack(rx.text(e["id"], weight="bold", size="2"), rx.text(LV(e, "type_en", "type_tr"), size="1", color="var(--muted)"),
                     rx.spacer(), rx.cond(e["flag"] != "", rx.badge("?", color_scheme="orange", size="1")),
                     class_name=rx.cond(S.selected == e["id"], "entrow selected", "entrow"), on_click=S.select(e["id"]), width="100%",
                     align="center", id="ent-" + e["id"])


def choice_group(t):
    """One box per type with look variants (static: the variant enum is fixed by the contract); shown only if the type is present."""
    cur = S.choice_current[t]
    cards = []
    for v in P.VARIANTS[t]:
        thumb = P.thumb_name(t, v)
        img = rx.image(src=f"/variants/{thumb}", width="72px", height="72px", class_name="vthumb") if (P.VARIANT_THUMBS / thumb).exists() \
            else rx.box("no preview", class_name="vthumb nothumb")
        cards.append(rx.box(img, rx.text(rx.cond(S.lang == "tr", VARIANT_LABEL["tr"][v], VARIANT_LABEL["en"][v]), size="1", class_name="vlabel",
                                          weight=rx.cond(cur == v, "bold", "regular")),
                            class_name=rx.cond(cur == v, "vcard selected", "vcard"), on_click=S.choose(t, v), id=f"card-{t}-{v}"))
    std = rx.tooltip(rx.button(L("standard"), on_click=S.choose(t, ""), size="1", variant=rx.cond(cur == "", "solid", "outline"),
                               disabled=(S.world_rev > 0) | (S.busy != ""), class_name="stdbtn", id=f"std-{t}"),
                     content=rx.cond(S.world_rev > 0, L("standard_after"), L("standard")))
    return rx.cond(S.choice_types.contains(t), rx.box(
        rx.hstack(rx.text(rx.cond(S.lang == "tr", TYPE["tr"][t].capitalize(), TYPE["en"][t].capitalize()), weight="bold", size="2"),
                  rx.text(S.choice_ids[t], size="1", color="var(--muted)"), std, spacing="2", align="center"),
        rx.hstack(*cards, spacing="2", margin_top="6px"), class_name="choicegroup", id=f"group-{t}"))


def choices_block():
    return section("choices", rx.el.p(L("choices_hint"), class_name="small"),
                   rx.el.details(rx.el.summary(rx.cond(S.lang == "tr", "Tema kitleri", "Asset kits")),
                       rx.flex(*[rx.box(
                           rx.image(src=f"/variants/{kit['preview']}", alt="", width="72px", height="72px", class_name="vthumb"),
                           rx.el.h4(rx.cond(S.lang == "tr", kit["tr"], kit["en"])),
                           rx.el.p(rx.cond(S.lang == "tr", kit["symbols_tr"], kit["symbols_en"]), class_name="small"),
                           rx.el.p(rx.cond(S.lang == "tr", kit["collision_tr"], kit["collision_en"]), class_name="small"),
                           rx.el.p("Kenney · CC0 1.0", class_name="small"),
                           rx.button(rx.cond(S.lang == "tr", "Kiti uygula", "Apply kit"), size="1", variant="outline",
                                     id=f"asset-kit-{key}", disabled=(S.world_rev > 0) | (S.busy != ""),
                                     on_click=S.choose_asset_kit(key)), class_name="choicegroup")
                           for key, kit in P.ASSET_KITS.items()], gap="3", wrap="wrap"), id="asset-kit-catalog"),
                   rx.flex(*[choice_group(t) for t in P.VARIANTS], wrap="wrap", gap="10px", width="100%", id="choices"))


def field(label_key, value):
    return rx.hstack(rx.text(L(label_key), size="1", color="var(--muted)", width="78px"), rx.text(value, size="2"), spacing="2", align="start")


def inspector():
    i = S.insp
    return section("inspector", rx.cond(
        S.selected == "", rx.text(L("inspector_empty"), size="1", color="var(--muted)"),
        rx.vstack(
            rx.text(i["id"], weight="bold", size="3"),
            field("type", LV(i, "type_en", "type_tr")), field("size", i["size"]),
            rx.cond(i["can_change_type"] == "1", rx.select(P.CHANGEABLE_TYPES, placeholder=L("change_type"),
                     on_change=lambda value: S.change_type(i["id"], value), size="1", id="inspector-type")),
            rx.cond(i["gameplay_symbol"] == "1", rx.hstack(
                rx.button(rx.cond(S.lang == "tr", "İşareti taşı", "Move symbol"), size="1", variant="outline",
                          id="move-gameplay-symbol", on_click=S.edit_route('move-symbol')),
                rx.button(rx.cond(S.lang == "tr", "İşareti sil", "Delete symbol"), size="1", variant="outline",
                          id="delete-gameplay-symbol", on_click=S.remove_gameplay_symbol))),
            rx.cond(i["building"] == "1", field("height", i["height"])), field("yaw", i["yaw"]),
            rx.hstack(rx.text(L("material"), size="1", color="var(--muted)", width="78px"),
                      rx.select(MATERIALS, value=i["material"], on_change=S.set_material, size="1"), spacing="2", align="center"),
            field("variant", i["variant"]),
            field("geometry", LV(i, "geo_en", "geo_tr")),
            rx.cond(i["flag"] != "", rx.text(L("flagged"), i["flag"], size="1", color="var(--warn)")),
            rx.cond(i["sugg"] != "", rx.hstack(rx.text(i["sugg"], size="1"), rx.button(L("confirm_height"), on_click=S.confirm_height, size="1"),
                                               spacing="2", align="center", wrap="wrap")),
            rx.tooltip(rx.text(L("provenance"), ": ", i["provenance"], size="1", color="var(--muted)", class_name="prov"), content=i["provenance"]),
            transform_controls(i),
            spacing="1", width="100%", id="inspector")),
        class_name="nsec inspector-box")


def objects_block():
    return rx.box(section("objects", rx.el.p(L("objects_hint"), class_name="small"),
                          rx.box(rx.foreach(S.entities, entity_row), class_name="objlist")),
                  inspector(), class_name="notes-grid")


def notebook():
    return section("notebook",
                   rx.el.p(L("notebook_hint"), class_name="small"),
                   rx.cond(S.log.length() == 0, rx.text(L("notebook_empty"), size="2", color="var(--muted)")),
                   rx.box(rx.foreach(S.log, lambda x: rx.box(rx.hstack(rx.text(x["time"], class_name="logtime"),
                                                                       rx.badge(x["kind"], variant="soft", size="1"), spacing="2"),
                                                             rx.text(x["text"], size="1"), class_name="logline")),
                          class_name="notebook"))


def timeline_block():
    return section("timeline", rx.hstack(
        rx.cond(S.timeline_items.length() == 0, rx.text(L("timeline_empty"), size="1", color="var(--muted)")),
        rx.foreach(S.timeline_items, lambda t: rx.hstack(rx.text(t["revision"], weight="bold", size="2"), rx.text(LV(t), size="1"),
                                                         class_name="tl tl-" + t["cls"], spacing="2", align="center")),
        spacing="3", align="center", wrap="wrap", id="timeline"))


METRICS = ("kn", "sim", "falls", "crossed", "jumps")  # T[lang]["cols"][1:], in this order


def metric_cell(key):
    if key == "kn":
        return lambda r: rx.table.cell(rx.text(r["kn"], class_name="res-" + r["result"]))
    return lambda r: rx.table.cell(r[key])


def results_table(rows, lang):
    """One column per tester and one row per measure."""
    cols = T[lang]["cols"]
    head = rx.table.row(rx.table.column_header_cell(cols[0], class_name="metric-col"),
                        rx.foreach(rows, lambda r: rx.table.column_header_cell(r["controller"])))
    body = [rx.table.row(rx.table.row_header_cell(cols[i + 1], class_name="metric-col"), rx.foreach(rows, metric_cell(k)))
            for i, k in enumerate(METRICS)]
    return rx.table.root(rx.table.header(head), rx.table.body(*body), variant="surface", size="1", width="100%", class_name="results")


# ----- screen 1: Draw -----
def excard(i, n):
    en_name, en_det, tr_name, tr_det = ex_label(n)
    tr = S.lang == "tr"
    return rx.el.button(
        rx.cond(S.example_thumbs.length() > i, rx.image(src=rx.get_upload_url(S.example_thumbs[i]["path"]), alt=""), rx.box(class_name="noimg")),
        rx.el.b(rx.cond(tr, tr_name, en_name)), rx.el.span(rx.cond(tr, tr_det, en_det)),
        class_name=rx.cond(S.example_name == n, "thumb excard sel", "thumb excard"), on_click=S.example(n),
        custom_attrs={"aria-label": rx.cond(tr, n, P.EXAMPLE_EN[n])})


def draw_screen():
    paper = rx.cond(
        S.drawing != "",
        rx.box(rx.el.span(class_name="tape t1"), rx.el.span(class_name="tape t2"),
               rx.image(src=rx.get_upload_url(S.drawing), alt="", on_click=S.open_zoom(S.drawing)),
               rx.el.span(rx.match(S.drawing_kind, ("image", L("syn_image")), ("upload", L("syn_upload")), L("syn_code")), class_name="tag",
                          id="drawing-tag"),
               class_name="paper", id="paper"),
        rx.box(rx.el.span(class_name="tape t1"), rx.el.span(class_name="tape t2"), rx.el.p(L("placeholder")), class_name="paper empty",
               id="paper"))
    side = rx.box(
        rx.upload(rx.box(L("upload_btn"), class_name="upload"), id="drawing", accept=IMAGES, max_files=1, multiple=False,
                  on_drop=S.upload(rx.upload_files(upload_id="drawing")), class_name="uploadzone"),
        rx.el.p(L("drop_hint"), class_name="small"),
        rx.el.p(L("or_example"), class_name="or"),
        *[excard(i, n) for i, n in enumerate(P.EXAMPLES)], class_name="b-side")
    return rx.fragment(
        rx.box(paper, side, class_name="b-start"),
        action(rx.cond(S.drawing != "", rx.fragment(primary(L("btn_life"), S.interpret, "interpret"), hint("hint_draw")), hint("hint_pick")),
               rx.cond(S.busy == "interpret", rx.el.span(rx.match(S.interpretation_phase,
                   ("sam-load", rx.cond(S.lang == "tr", "SAM 3.1 yükleniyor", "Loading SAM 3.1")),
                   ("sam-masks", rx.cond(S.lang == "tr", "Nesne maskeleri ayrılıyor", "Segmenting objects")),
                   ("gemma-verify", rx.cond(S.lang == "tr", "Gemma adayları kontrol ediyor", "Gemma is checking candidates")),
                   ("geometry", rx.cond(S.lang == "tr", "Dünya geometrisi hazırlanıyor", "Preparing world geometry")),
                   rx.cond(S.lang == "tr", "Kırmızı rota ayrılıyor", "Extracting the red route")),
                   id="interpretation-phase", aria_live="polite", class_name="small")),
               rx.cond(S.view_draw & (S.overlay != ""), textlink(L("back_world"), S.hide_draw)),
               summary=L("ln_draw")),
        notes(
            section("world_size", rx.hstack(rx.input(value=S.width_m, on_change=S.set_w, width="80px", size="2"), rx.text("×"),
                                            rx.input(value=S.height_m, on_change=S.set_h, width="80px", size="2"), align="center"),
                    rx.hstack(busy_btn(L("gemma"), S.read_scale, "gemma", variant="soft", size="1"),
                              rx.cond(S.scale_note != "", rx.text(L("note_on_drawing"), rx.code(S.scale_note), size="1")),
                              spacing="2", align="center", margin_top="6px")),
            section("method", rx.radio_cards.root(rx.radio_cards.item(rx.text(L("cv"), size="2"), value="cv"),
                                                  rx.radio_cards.item(rx.text(L("hybrid"), size="2"), value="hybrid"),
                                                  value=S.mode, on_value_change=S.set_mode, columns="2", size="1", gap="2", id="method")),
            notebook()))


# ----- screen 2: Bring to life -----
def confirm_row(c):
    return rx.box(
        rx.box(rx.el.button(c["id"], on_click=[S.select(c["id"]), S.open_notes], class_name="idlink"),
               rx.el.span(LV(c, "type_en", "type_tr"), class_name="muted small"), class_name="crow-head"),
        rx.el.p(c["reason"], class_name="warn small"),
        rx.hstack(
            rx.button(L("confirm_btn"), on_click=S.confirm(c["id"]), size="1", variant="soft", id="confirm-" + c["id"]),
            rx.cond(c["proposal"] != "",
                    rx.button(L("extend_btn"), " (", c["proposal"], " m)", on_click=S.extend(c["id"]), size="1", variant="soft",
                              id="extend-" + c["id"])),
            rx.cond(c["changeable"] == "1",
                    rx.select(P.CHANGEABLE_TYPES, placeholder=L("change_type"), on_change=lambda v: S.change_type(c["id"], v), size="1")),
            rx.button(L("delete_btn"), on_click=S.remove(c["id"]), size="1", variant="ghost", color_scheme="red"),
            spacing="2", wrap="wrap"),
        class_name="confirmrow")


def water_controls():
    return rx.cond(
        S.water_pending,
        rx.vstack(
            rx.text(rx.cond(S.lang == "tr", "Çizimde üstten alta uzanan bir nehir var mı?",
                            "Is there a river from the top edge to the bottom edge?"), size="2", weight="bold"),
            rx.hstack(
                rx.button(rx.cond(S.lang == "tr", "Nehir yok", "No river"), on_click=S.answer_water({}), size="1", variant="outline"),
                rx.button(rx.cond(S.lang == "tr", "Nehir var", "There is a river"), on_click=S.show_water_form, size="1", variant="outline"),
                wrap="wrap"),
            rx.cond(S.water_form, rx.form(
                rx.vstack(
                    rx.el.label(rx.cond(S.lang == "tr", "Üst kenardaki merkez X (m)", "Top-edge center X (m)"),
                                rx.input(name="top_x", type="number", step="any", required=True)),
                    rx.el.label(rx.cond(S.lang == "tr", "Alt kenardaki merkez X (m)", "Bottom-edge center X (m)"),
                                rx.input(name="bottom_x", type="number", step="any", required=True)),
                    rx.el.label(rx.cond(S.lang == "tr", "Nehir genişliği (m)", "River width (m)"),
                                rx.input(name="width", type="number", step="any", required=True)),
                    rx.button(rx.cond(S.lang == "tr", "Nehri ekle", "Add the river"), type="submit", size="1")),
                on_submit=S.answer_water)),
            spacing="2", id="confirm-water"))


def ink_controls():
    def mark_button(mark):
        kind = rx.match(mark['kind'], ('start', rx.cond(S.lang == 'tr', 'Başlangıç', 'Start')),
                        ('checkpoint', rx.cond(S.lang == 'tr', 'Kontrol noktası', 'Checkpoint')),
                        rx.cond(S.lang == 'tr', 'Toplanabilir nesne', 'Collectible'))
        return rx.button(kind, ' · ', mark['label'], on_click=S.preview_ink_mark(mark['u'], mark['v'], mark['kind']),
                         size='1', variant='outline', custom_attrs={'data-ink-kind': mark['kind']})

    return rx.el.details(rx.el.summary(rx.cond(S.lang == 'tr', 'Çizimdeki oynanış işaretleri', 'Gameplay marks on paper')),
        rx.el.p(rx.cond(S.lang == 'tr', 'Turkuaz daire başlangıç, mor kare kontrol noktası, sarı baklava toplanabilir nesne.',
                       'Cyan circle for start, violet square for checkpoint, gold diamond for collectible.'), class_name='small'),
        rx.button(rx.cond(S.lang == 'tr', 'İşaretleri tara', 'Scan marks'), size='1', variant='outline',
                  on_click=S.scan_ink_marks, id='scan-gameplay-ink'),
        rx.cond(S.ink_scanned & (S.ink_marks.length() == 0), rx.el.p(rx.cond(S.lang == 'tr', 'Bekleyen işaret yok.', 'No marks to review.'), class_name='small')),
        rx.flex(rx.foreach(S.ink_marks, mark_button), gap='2', wrap='wrap'), id='ink-controls')


def life_screen():
    return rx.fragment(
        rx.box(
            scene_map(L("drawing_caption")),
            rx.box(water_controls(), route_warning(), route_edit_controls(), ink_controls(), rx.el.h3(L("confirm_title")),
                   rx.cond(S.confirm_items.length() == 0, rx.el.p(L("confirm_none"), class_name="muted"),
                           rx.box(rx.foreach(S.confirm_items, confirm_row), id="confirmations", class_name="confirmlist")),
                   rx.cond(S.unconfirmed > 0, rx.el.p(S.unconfirmed, L("unconfirmed"), class_name="warn small", id="unconfirmed")),
                   rx.cond(S.night, rx.el.p(L("night_line"), class_name="small", id="night-line")),  # R-32
                   class_name="card sidecard"),
            class_name="b-grid"),
        action(primary(L("btn_build"), S.build_world, "build", disabled=S.water_pending | (S.busy != "")),
               hint("hint_life"), summary=L("ln_life")),
        notes(choices_block(), objects_block(),
              section("notes_btn", busy_btn(L("notes_btn"), S.read_notes, "notes", size="1", variant="outline"),
                      rx.el.p(L("notes_hint"), class_name="small")),
              notebook()))


# ----- screens 3 and 4: Test and the result -----
def view_media():
    vid = rx.box(rx.box(rx.video(src=rx.get_upload_url(S.video), controls=True, muted=True, loop=True, playing=True, width="100%", height="auto"),
                        class_name="media-frame"),
                 rx.el.p(L("video_caption"), S.video_note, class_name="caption"), class_name="media")
    return rx.cond(S.map_trace != "",
                   figure(S.map_trace, rx.cond(S.lang == "tr", "Mavi çizgi kaydedilen Unreal izi. Kırmızı çarpı kaçırılan nokta.",
                       "Blue line shows the recorded Unreal trace. A red cross marks a missed checkpoint."), "700px"),
                   rx.cond(S.view_tab == "drawing", scene_map(L("drawing_caption")),
                   rx.cond((S.view_tab == "video") & (S.video != ""), vid,
                   rx.cond((S.view_tab == "editor") & (S.editor_img != ""), media(S.editor_img, rx.fragment(L("editor_caption"), S.editor_note)),
                           rx.cond((S.view_tab == "plot") & (S.plot != ""), media(S.plot, L("plot_caption")),
                                   rx.cond(S.render != "", media(S.render, L("render_caption")),
                                           scene_map(L("not_tested_caption"))))))))


def pills():
    def pill(v, key, exists):
        return rx.cond(exists, rx.el.button(L(key), on_click=S.set_tab(v), class_name=rx.cond(S.view_tab == v, "pill sel", "pill")))
    return rx.box(pill("drawing", "bulb_draw", S.overlay != ""), pill("render", "view_render", S.render != ""), pill("video", "view_video", S.video != ""),
                  pill("editor", "view_editor", S.editor_img != ""), pill("plot", "view_plot", S.plot != ""), class_name="pills")


def tools():
    return rx.box(
        busy_btn(L("render_btn"), S.do_render, "render", variant="soft", size="1"),
        rx.cond(S.editor_ok, busy_btn(L("editor_btn"), S.editor_show, "editor", variant="soft", size="1")),
        rx.cond(S.editor_ok, busy_btn(rx.cond(S.lang == "tr", "Editör değişikliklerini incele", "Preview Editor transforms"),
                                    S.editor_pull('preview', 'fail'), 'editor-pull', variant="outline", size="1", id="editor-pull-preview")),
        rx.button(rx.cond(S.lang == "tr", "Sahne JSON indir", "Export scene JSON"), on_click=S.export_scene,
                  disabled=S.busy != "", size="1", variant="outline", id="export-portable-scene"),
        rx.button(L("play_btn"), on_click=S.play, disabled=S.busy != "", variant="soft", size="1"),
        # R-33: only when the current revision has a playtest result (no disabled button, R-29)
        rx.cond(S.race_ready & (S.busy == ""), rx.button(L("race_btn"), on_click=S.race, variant="soft", size="1", id="race-btn")),
        busy_btn(L("video_btn"), S.record_video, "video", variant="soft", size="1"),
        rx.cond(S.undo_targets.length() > 0,
                rx.button(rx.cond(S.lang == "tr", "Geri al", "Undo"), on_click=S.undo_world,
                          disabled=S.busy != "", variant="outline", size="1", id="undo-world")),
        rx.cond(S.play_note != "", rx.el.span(L("play_note"), " (", S.play_note, ")", class_name="small muted")),
        class_name="tools")


def editor_pull_panel():
    return rx.cond((S.editor_pull_message != '') | (S.editor_pull_rows.length() > 0), rx.vstack(
        rx.el.p(S.editor_pull_message, class_name="small"),
        rx.foreach(S.editor_pull_rows, lambda row: rx.el.p(row, class_name="small")),
        rx.cond(S.editor_pull_pending, rx.hstack(
            rx.cond(S.editor_pull_conflict,
                    rx.fragment(rx.button(rx.cond(S.lang == "tr", "Studio değerlerini koru", "Keep Studio values"),
                                          on_click=S.editor_pull('apply', 'keep_user'), size="1", disabled=S.busy != ""),
                                rx.button(rx.cond(S.lang == "tr", "Unreal değerlerini kullan", "Use Editor values"),
                                          on_click=S.editor_pull('apply', 'take_patch'), size="1", disabled=S.busy != "")),
                    rx.button(rx.cond(S.lang == "tr", "Dönüşümleri kaydet", "Save transforms"),
                              on_click=S.editor_pull('apply', 'fail'), size="1", id="editor-pull-apply", disabled=S.busy != "")),
            rx.button(rx.cond(S.lang == "tr", "Vazgeç", "Cancel"), on_click=S.cancel_editor_pull,
                      size="1", variant="outline", disabled=S.busy != ""), wrap="wrap")), id="editor-pull-panel"))


def fix_block():
    return rx.cond(S.has_sketch_before & (S.stage == 3), rx.box(
        rx.el.h3(L("the_fix")),
        rx.el.p(L("fix_line"), S.sketch_before["bridge_m"], " m → ", S.sketch["bridge_m"], " m"),
        rx.box(rx.box(rx.el.small(L("before")), sketch_box(S.sketch_before)), rx.box(rx.el.small(L("after")), sketch_box(S.sketch)), class_name="ba"),
        id="fix-block"))


def verdict_card():
    bridge_line = rx.el.p(rx.cond(S.lang == "tr", S.bridge_tr, S.bridge_en), class_name="small")
    crossing_line = rx.cond(S.crossing_en != "",
                           rx.el.p(rx.cond(S.lang == "tr", S.crossing_tr, S.crossing_en),
                                   class_name="warn small", id="crossing-warning"))
    test_part = rx.box(rx.el.p(L("test_sub")), rx.cond(S.has_sketch & (S.stage != 3), rx.fragment(sketch_box(S.sketch), bridge_line)))
    result_part = rx.fragment(
        gauge(), kn_lines(),
        rx.cond(S.learned_fail, rx.box(rx.el.h3(L("why")), bridge_line, rx.cond(S.has_sketch, rx.box(sketch_box(S.sketch), id="sketch")))))
    return rx.box(rx.cond(S.screen == "result", result_part, test_part), route_warning(), route_edit_controls(), crossing_line, fix_block(),
                  class_name="card sidecard", id="verdict")


def route_warning():
    return rx.cond(S.route_issue_en != "", rx.el.p(rx.cond(S.lang == "tr", S.route_issue_tr, S.route_issue_en),
                                                   class_name="warn small", id="route-warning"))


def route_edit_controls():
    return rx.cond(S.route_edit == "map-test", rx.fragment(), rx.cond(S.route_edit != "", rx.vstack(
        rx.el.p(rx.cond(S.lang == "tr", "Haritada noktaları sırayla seç.", "Select points on the drawing in order.")),
        rx.hstack(rx.button(rx.cond((S.route_edit == "start") | (S.route_edit == "redraw"),
                                    rx.cond(S.lang == "tr", "Rotayı kaydet", "Save route"),
                                    rx.cond(S.lang == "tr", "İşareti kaydet", "Save symbol")),
                           id="save-route", on_click=S.save_route),
                  rx.button(rx.cond(S.lang == "tr", "Vazgeç", "Cancel"), on_click=S.edit_route(""), variant="outline"))),
        rx.hstack(rx.cond(S.route_info != "0", rx.button(rx.cond(S.lang == "tr", "Başlangıcı taşı", "Move start"),
                  id="move-route-start", on_click=S.edit_route("start"), size="1", variant="outline")),
                  rx.button(rx.cond(S.lang == "tr", "Rotayı çiz", "Draw route"), id="redraw-route",
                            on_click=S.edit_route("redraw"), size="1", variant="outline"),
                  rx.button(rx.cond(S.lang == "tr", "Kontrol noktası ekle", "Add checkpoint"), id="add-checkpoint",
                            on_click=S.edit_route("checkpoint"), size="1", variant="outline"),
                  rx.button(rx.cond(S.lang == "tr", "Toplanabilir nesne ekle", "Add collectible"), id="add-collectible",
                            on_click=S.edit_route("collectible"), size="1", variant="outline"), wrap="wrap")))


def map_test_panel():
    def tr(turkish, english):
        return rx.cond(S.lang == "tr", turkish, english)

    def card(row):
        return rx.box(
            rx.hstack(rx.text(row["name"], weight="bold"),
                      rx.cond(row["status"] == "pass", rx.badge(tr("Geçti", "Pass"), color_scheme="green"),
                              rx.cond(row["status"] == "fail", rx.badge(tr("Kaldı", "Fail"), color_scheme="red"),
                                      rx.badge(row["status"], color_scheme="gray"))), justify="between"),
            rx.cond(row["checkpoint"] != "", rx.text(row["checkpoint"], size="1", color="var(--muted)")),
            rx.cond(row["summary"] != "", rx.text("r", S.world_rev, " · ", row["summary"], size="2", weight="medium")),
            rx.cond(row["previous"] != "", rx.text(row["previous"], size="1", color="var(--muted)")),
            rx.hstack(
                rx.button(tr("Çalıştır", "Run"), size="1", variant="outline", disabled=S.busy != "",
                          on_click=S.run_map_suite(row["id"])),
                rx.cond(row["summary"] != "", rx.button(tr("İzi aç", "View trace"), size="1", variant="outline",
                          disabled=S.busy != "", on_click=S.open_map_result(row["id"]))),
                rx.cond(row["missed"] == "1", rx.button("Level Doctor", size="1", variant="soft",
                          disabled=S.busy != "", on_click=S.preview_map_repair(row["id"]))), wrap="wrap"),
            class_name="map-test-card", custom_attrs={"data-map-case": row["name"], "data-test-status": row["status"]})

    authoring = rx.vstack(
        rx.text(tr("Haritada başlangıç, rota ve bitiş noktalarını sırayla seç.", "Pick the start, route and finish on the map."), size="2"),
        rx.input(placeholder=tr("Test adı", "Test name"), aria_label=tr("Test adı", "Test name"), id="map-test-name",
                 value=S.map_name, on_change=S.name_map_test, max_length=64),
        rx.el.label(tr("Zorunlu kontrol noktası (isteğe bağlı)", "Required checkpoint (optional)"),
                    rx.select(S.map_checkpoints, value=S.map_checkpoint, on_change=S.choose_map_checkpoint, size="1")),
        rx.el.label(tr("Bitişi tezgâha bağla (isteğe bağlı)", "Attach finish to a stall (optional)"),
                    rx.select(S.map_stalls, value=S.map_goal, on_change=S.choose_map_goal, size="1")),
        rx.hstack(rx.button(tr("Testi kaydet", "Save test"), id="save-map-test", on_click=S.save_map_test,
                           disabled=(S.route_draft.length() < 2) | (S.map_name == ""), size="1"),
                  rx.button(tr("Vazgeç", "Cancel"), on_click=S.edit_map_test(""), size="1", variant="outline")))

    return rx.box(
        rx.hstack(rx.heading(tr("Harita testleri", "Map playtests"), size="4"), rx.text("r", S.world_rev, size="1"),
                  justify="between", align="center"),
        rx.foreach(S.map_cases, card),
        rx.cond(S.busy == "map-suite", rx.box(rx.text(S.map_job_label, " · ", S.phase, size="1"),
                                            rx.progress(value=S.progress), id="map-suite-progress")),
        rx.cond(S.route_edit == "map-test", authoring,
                rx.hstack(rx.button(tr("Haritada test çiz", "Draw a test"), on_click=S.edit_map_test("map-test"),
                                    variant="outline", size="1", id="draw-map-test", disabled=S.busy != ""),
                          rx.cond(S.map_cases.length() > 0,
                                  rx.button(tr("Tüm testleri çalıştır", "Run all tests"), on_click=S.run_map_suite(""),
                                            size="1", id="run-map-suite", disabled=S.busy != "")), wrap="wrap")),
        rx.cond(S.map_trace != "", rx.vstack(
            rx.el.select(rx.foreach(S.map_runs, lambda item: rx.el.option(item["label"], value=item["value"])),
                         value=S.map_run_index.to_string(), on_change=S.open_map_run, aria_label=tr("Koşu", "Recorded trial")),
            rx.cond(S.has_map_repair,
                    rx.box(rx.text(tr("Level Doctor · Yeşil halka, kontrol noktasının önerilen yeni yeri.",
                                     "Level Doctor · The green ring is the proposed checkpoint position."), size="2"),
                           rx.button(tr("Onayla ve tekrar test et", "Approve and retest"), id="approve-map-repair",
                                     on_click=S.approve_map_repair, disabled=S.busy != "", size="1"))),
            rx.button(tr("İzi kapat", "Close trace"), size="1", variant="outline", on_click=S.close_map_result))),
        rx.cond((S.demo_key == "market") & (S.world_rev == 1),
                rx.button(tr("İkinci pazar çizimini aç", "Open the second market drawing"), size="1",
                          id="market-redraw", variant="outline", on_click=S.start_revise, disabled=S.busy != "")),
        class_name="card map-tests", id="map-tests")


def test_screen():
    test_btn = primary(rx.cond((S.fixed_rev == S.world_rev) & (S.world_rev > 0), L("btn_retest"), L("btn_test")),
                       S.playtest, "playtest", disabled=(S.route_info == "0") | S.route_bad_start | (S.busy != ""))
    act = rx.cond(
        S.screen == "result",
        action(rx.cond(S.learned_fail & S.fix_ready, primary(L("btn_fix"), S.suggest_fix, "fix"), primary(L("btn_next"), S.start_revise, "next", bolt=False)),
               summary=rx.fragment(L("ln_result_a"), S.job8, ", seed ", S.seed, ", ", S.jitter, " m", L("ln_result_b"))),
        action(test_btn, rx.cond(S.fix_ready & (S.busy == ""), textlink(L("btn_fix"), S.suggest_fix, id="preview-crossing-repair")),
               rx.cond(S.busy == "playtest", rx.box(rx.el.span(S.phase, class_name="small"), rx.progress(value=S.progress, width="160px"),
                                                              class_name="progressbox"), hint("hint_test")),
               summary=L("ln_test")))
    return rx.fragment(
        rx.box(rx.box(pills(), view_media(), tools(), editor_pull_panel(), class_name="mediacol"),
               rx.box(map_test_panel(), verdict_card(), class_name="map-test-sidebar"), class_name="b-grid map-test-grid"),
        act,
        notes(
            rx.cond(S.seed != "", rx.el.p(L("job"), " ", S.job, " · seed ", S.seed, " · ", L("jitter"), " ", S.jitter, " m", class_name="small",
                                          id="job-line")),
            rx.cond(S.results_en.length() > 0, rx.box(rx.cond(S.lang == "tr", results_table(S.results_tr, "tr"), results_table(S.results_en, "en")),
                                                       overflow_x="auto", width="100%", id="results")),
            rx.cond(S.race_ready & (S.busy == ""),
                    rx.button(L("export_btn"), on_click=S.export_playtest, variant="outline", size="1", id="export-playtest")),
            rx.cond(~S.editor_ok, rx.box(
                rx.el.p(L("editor_btn"), ": ", rx.cond(S.editor_reason != "", S.editor_reason, L("editor_checking")),
                        class_name="warn small", id="editor-reason"),
                textlink(L("recheck"), S.check_editor))),
            rx.el.p(L("test_note"), class_name="small"),
            section("tester", rx.segmented_control.root(rx.segmented_control.item(L("walking"), value="both"),
                                                        rx.segmented_control.item(L("jumping"), value="both_jump"),
                                                        value=S.tester, on_change=S.set_tester, size="1", id="tester")),
            timeline_block(),
            rx.cond(S.video_note != "", rx.el.p(L("video_caption"), S.video_note, class_name="small")),
            rx.cond(S.editor_note != "", rx.el.p(L("editor_caption"), S.editor_note, class_name="small", id="editor-note")),
            rx.cond(S.play_note != "", rx.el.p(L("play_note"), " (", S.play_note, ")", class_name="small")),
            choices_block(), objects_block(),
            rx.hstack(rx.button(L("quick_edit"), on_click=S.roof_stone, variant="outline", size="1"),
                      rx.cond((S.screen == "test") | (S.learned_fail & S.fix_ready), textlink(L("btn_next"), S.start_revise, id="revise-link")),
                      spacing="4", align="center"),
            notebook()))


# ----- Fix -----
def fix_screen():
    def option(row):
        return rx.button(LV(row), on_click=S.choose_fix(row["kind"]),
                         variant=rx.cond(S.fix_choice == row["kind"], "solid", "outline"), size="2")

    return rx.fragment(
        rx.box(rx.flex(rx.foreach(S.fix_choices, option), wrap="wrap", gap="2", margin_bottom="3"),
               rx.grid(figure(S.fix_before, L("before"), "330px"), figure(S.fix_after, L("after"), "330px"),
                       columns=rx.breakpoints(initial="1", md="2"), gap="3"),
               rx.el.p(S.fix_text, id="fix-text"), rx.el.p(L("fix_note"), class_name="honest"), class_name="card", id="fix-card"),
        action(primary(L("btn_apply_fix"), S.apply_fix, "applyfix", disabled=S.fix_choice == ""),
               textlink(L("back"), S.cancel_fix), summary=L("ln_fix")),
        notes(rx.el.p(L("mcp_call"), class_name="small"), rx.code(S.fix_call, size="1", class_name="mcpcall", id="mcp-call"), notebook()))


# ----- Revise (the next drawing) -----
def ambiguous_row(m):
    return rx.text("• ", m["new"], " → ", m["old"], " (cost ", m["cost"], " m, margin ", m["margin"], " m)", size="1")


def reshaped_row(m):
    return rx.text("• ", m["new"], " → ", m["old"], ": ", m["change"], size="1")


def revise_screen():
    side = rx.box(
        rx.upload(rx.box(L("rev_upload"), class_name="upload"), id="rev", accept=IMAGES, max_files=1, multiple=False,
                  on_drop=S.upload_rev(rx.upload_files(upload_id="rev")), class_name="uploadzone"),
        rx.el.p(L("or_example"), class_name="or"),
        rx.cond((S.demo_key == "market") & (S.world_rev == 1),
                rx.el.button(rx.cond(S.lang == "tr", "İkinci pazar çizimini incele", "Review the second market drawing"),
                             on_click=S.plan_demo_redraw, class_name="choicebtn", id="market-redraw-review")),
        *[rx.el.button(rx.cond(S.lang == "tr", T["tr"]["example"] + n, T["en"]["example"] + P.EXAMPLE_EN[n]), on_click=S.plan_example(n),
                       class_name="choicebtn", disabled=S.busy != "") for n in P.REV_EXAMPLES],
        rx.cond(S.busy == "revision", rx.hstack(rx.spinner(), rx.text(L("working"), size="2"), align="center")),
        class_name="b-side")
    plan = rx.box(
        rx.el.h3(L("changes")),
        water_controls(),
        rx.box(rx.cond(S.rev_ops.length() == 0, rx.text(L("no_changes"), size="1"), rx.foreach(S.rev_ops, lambda o: rx.text("• ", o, size="1"))),
               id="changes"),
        rx.cond(S.ambiguous.length() > 0,
                rx.vstack(rx.text(L("ambiguous"), weight="bold", size="1", color="var(--warn)"), rx.foreach(S.ambiguous, ambiguous_row),
                          spacing="1", id="ambiguous"),
                rx.text(L("no_ambiguous"), size="1", color="var(--muted)", id="no-ambiguous")),
        rx.cond(S.reshaped.length() > 0,
                rx.vstack(rx.text(L("reshaped"), weight="bold", size="1", color="var(--warn)"), rx.foreach(S.reshaped, reshaped_row),
                          spacing="1", id="reshaped")),
        rx.cond((S.ambiguous.length() > 0) | (S.reshaped.length() > 0),
                rx.checkbox(L("checked"), checked=S.matches_checked, on_change=S.set_checked, size="2", id="matches-checked")),
        rx.cond(S.preserved.length() > 0, rx.text(L("preserved"), ": ", S.preserved.join(", "), size="1", id="preserved")),
        rx.cond(S.conflicts.length() > 0, rx.text(L("conflicts"), ": ", S.conflicts.join("; "), size="1", color="var(--red-d)")),
        rx.box(figure(S.rev_overlay, "", "300px"), width="80%"),
        class_name="card revcard")
    return rx.fragment(
        rx.box(side, rx.cond(S.rev_planned, plan, rx.box(rx.el.p(L("rev_sub")), class_name="card revcard")), class_name="b-start"),
        action(rx.cond(S.rev_planned,
                       rx.fragment(primary(L("btn_patch"), S.apply_rev, "apply", disabled=S.apply_blocked | (S.conflicts.length() > 0), id="apply-patch"),
                                   rx.cond(S.conflicts.length() > 0, rx.hstack(
                                       rx.button(L("apply_keep"), on_click=S.apply_rev_keep, size="3", variant="soft", disabled=S.apply_blocked),
                                       rx.button(rx.cond(S.lang == 'tr', 'Yeni çizim değerlerini kullan', 'Use the new drawing values'),
                                                 on_click=S.apply_rev_take, size="3", variant="outline", disabled=S.apply_blocked)))),
                       hint("hint_rev")),
               textlink(L("back"), S.stop_revise), summary=L("ln_rev")),
        notes(rx.cond(S.ambiguous.length() > 0, rx.box(rx.foreach(S.ambiguous, ambiguous_row)), rx.text(L("no_ambiguous"), size="1")), notebook()))


def zoom_dialog():
    return rx.dialog.root(rx.dialog.content(rx.image(src=rx.get_upload_url(S.zoom), width="100%"),
                                            rx.dialog.close(rx.button(L("close"), variant="soft", margin_top="10px")),
                                            max_width="96vw", width="96vw", on_pointer_down_outside=S.close_zoom),
                          open=S.zoom != "", on_open_change=lambda _: S.close_zoom())


def main():
    return rx.el.main(
        rx.cond(S.error != "", rx.callout(S.error, icon="triangle_alert", color_scheme="red", margin_bottom="10px")),
        rx.cond(S.zap & (S.screen == "test"), rx.box(class_name="zap", id="zap", custom_attrs={"aria-hidden": "true"})),  # R-32 lightning
        bubble(),
        rx.match(S.screen, ("life", life_screen()), ("test", test_screen()), ("result", test_screen()), ("fix", fix_screen()),
                 ("revise", revise_screen()), draw_screen()),
        class_name="m-main", custom_attrs={"data-screen": S.screen, "data-stage": S.stage})


def index():
    return rx.box(rx.script(src="/scene-map.js"), header(), rx.box(left(), main(), class_name="m-root"), zoom_dialog(),
                  class_name=rx.cond(S.demo_key != "", "lab-wall demo-preset", "lab-wall"), id="lab")


app = rx.App(theme=rx.theme(appearance="light", accent_color="grass", gray_color="sand", radius="large"),
             stylesheets=["/lab/lab.css", "/studio.css"])
app.add_page(index, title="Sketch World Studio", on_load=[S.load_demo_world, S.check_editor, S.load_examples])
