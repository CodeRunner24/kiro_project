"""Sketch World Studio (R-18): drawing -> interpretation -> your choices -> Unreal world -> RL playtest -> revision, one screen.

English first with a TR toggle. Every result shown comes from pipeline.py (real code, Unreal or the editor's MCP server);
features that are not available (editor closed, no world yet) are shown disabled with the reason.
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

MATERIALS = ["grass", "water", "wood", "brick", "mud", "stone"]
TYPE = {
    "en": dict(terrain="terrain", river="river", bridge="bridge", house="house", forest="forest", road="road", rock="rock", fence="fence",
               lake="lake", tower="tower", hill="hill", meadow="meadow", field="field", sand="sand", windmill="windmill",
               watermill="watermill", well="well", campfire="campfire", tent="tent", lamp="lamp", stall="stall"),
    "tr": dict(terrain="zemin", river="nehir", bridge="köprü", house="ev", forest="orman", road="yol", rock="kaya", fence="çit",
               lake="göl", tower="kule", hill="tepe", meadow="çayır", field="tarla", sand="kum", windmill="yel değirmeni",
               watermill="su değirmeni", well="kuyu", campfire="kamp ateşi", tent="çadır", lamp="fener", stall="tezgâh"),
}
VARIANT_LABEL = {
    "en": dict(lawn="Lawn", meadow_flowers="Flower meadow", dry_grass="Dry grass", autumn="Autumn", oak="Oak", pine="Pine", mixed="Mixed",
               wood="Wood", stone="Stone", brick="Brick", dirt="Dirt", cobble="Cobblestone", stone_square="Square stone", hexagon="Hexagonal"),
    "tr": dict(lawn="Çimen", meadow_flowers="Çiçekli çayır", dry_grass="Kuru ot", autumn="Sonbahar", oak="Meşe", pine="Çam", mixed="Karışık",
               wood="Ahşap", stone="Taş", brick="Tuğla", dirt="Toprak", cobble="Arnavut kaldırımı", stone_square="Kare taş", hexagon="Altıgen"),
}
STEPS = ("step_draw", "step_interpret", "step_world", "step_playtest", "step_revise")
T = {
    "en": dict(
        tagline="From a paper drawing to a playable Unreal world, tested with real physics.",
        step_draw="Draw", step_interpret="Interpret", step_world="World", step_playtest="Playtest", step_revise="Revise",
        drop="Drop a photo here", drop_hint="JPG / PNG · red pen route, note “WORLD: 60 m x 40 m” in a corner", upload="Upload",
        or_example="or an example (none is a real hand drawing):", drawing_caption="What the system sees: outlines are objects, the magenta line is the red route",
        objects="Objects", objects_hint="Click an object to inspect it; ‘?’ = needs your confirmation.",
        interpret_title="Interpret", interpret_sub="Gemma reads the scale note; geometry comes from CV or SAM 3.1 + Gemma checks.",
        world_size="World size (m)", gemma="Gemma reads the note", note_on_drawing="Note on the drawing: ", method="Geometry method",
        cv="Fast CV · <1 s", hybrid="Hybrid SAM 3.1 + Gemma · ~40 s", interpret_btn="Interpret drawing",
        notes_btn="Read height notes (Gemma)", notes_hint="Optional: Gemma reads written notes such as ‘H 6 m’; code parses the number; you confirm.",
        world_title="World", world_sub="Your choices, then the validated scene becomes a versioned world.",
        choices="Your choices", choices_hint="Pick a look per type. Thumbnails are real Unreal captures of a test fixture.",
        standard="Standard", standard_after="The standard look can be restored only before the world is built.",
        confirm_title="Needs your confirmation", confirm_none="Nothing to confirm.", confirm_btn="Confirm", delete_btn="Delete",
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
        no_ambiguous="No ambiguous matches.", checked="I checked the matches", apply_rev="Apply patch",
        apply_keep="Apply, keep my edits", conflicts="Conflicts with your edits", preserved="Kept as your choices/edits",
        if_fall="If the test fails:", suggest_fix="Suggest fix", apply_fix="Apply suggestion",
        mcp_call="Same fix as a sketch-world MCP call for the Kiro agent (the Studio does not run the agent):",
        retest="Then start the playtest again.",
        view_render="Unreal render", view_video="RL video", view_editor="Editor capture", view_plot="Playtest map",
        render_btn="Render in Unreal (~30 s, opens a window)", editor_btn="Show in Unreal Editor", play_btn="Play it yourself",
        video_btn="Video from the tester's view (~45 s, opens a window)", need_world="Build the world first.",
        empty_view="Nothing here yet.", render_caption="Unreal Engine 5.8, the engine's own image (perspective)",
        video_caption="Real Unreal, chase camera — ", editor_caption="Unreal Editor viewport capture (engine render) — ",
        plot_caption="Recorded movement (top-down)", play_note="A game window opens; the same character, you control it.",
        inspector="Inspector", inspector_empty="Select an object on the left.", type="type", size="size", height="height", yaw="yaw",
        material="material", variant="look", provenance="provenance", geometry="geometry", flagged="needs confirmation: ",
        confirm_height="Confirm suggested height", quick_edit="Manual edit: house roof/material = stone",
        notebook="Lab notebook", notebook_hint="Every step is logged with its real output (entries in Turkish).",
        notebook_empty="Nothing yet. Start with a drawing.", timeline="Revision timeline", timeline_empty="No world yet.",
        working="working…", close="Close", editor_checking="checking the editor…", recheck="Check again"),
    "tr": dict(
        tagline="Kâğıttaki çizimden oynanabilir Unreal dünyasına — ve gerçek fizikle sına.",
        step_draw="Çiz", step_interpret="Yorumla", step_world="Dünya", step_playtest="Test", step_revise="Geliştir",
        drop="Fotoğrafı buraya bırak", drop_hint="JPG / PNG · kırmızı kalemle rota, köşede “WORLD: 60 m x 40 m”", upload="Yükle",
        or_example="ya da örnek (hiçbiri gerçek el çizimi değil):", drawing_caption="Sistemin gördüğü: çizgiler nesneler, pembe çizgi kırmızı rota",
        objects="Nesneler", objects_hint="İncelemek için bir nesneye tıkla; ‘?’ = onayın gerekiyor.",
        interpret_title="Yorum", interpret_sub="Gemma ölçü notunu okur; geometri CV ya da SAM 3.1 + Gemma denetimiyle çıkar.",
        world_size="Dünya ölçüsü (m)", gemma="Gemma okusun", note_on_drawing="Çizimdeki not: ", method="Geometri yöntemi",
        cv="Hızlı CV · <1 s", hybrid="Hibrit SAM 3.1 + Gemma · ~40 s", interpret_btn="Çizimi yorumla",
        notes_btn="Yükseklik notlarını oku (Gemma)", notes_hint="İsteğe bağlı: Gemma ‘H 6 m’ gibi yazılı notları okur; sayıyı kod çıkarır; sen onaylarsın.",
        world_title="Dünya", world_sub="Önce seçimlerin; sonra doğrulanan sahne sürümlü dünyaya dönüşür.",
        choices="Senin seçimlerin", choices_hint="Her tür için bir görünüm seç. Küçük resimler bir test sahnesinin gerçek Unreal görüntüleridir.",
        standard="Standart", standard_after="Standart görünüme yalnız dünya oluşturulmadan önce dönülebilir.",
        confirm_title="Onayın gerekiyor", confirm_none="Onaylanacak bir şey yok.", confirm_btn="Onayla", delete_btn="Sil",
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
        no_ambiguous="Belirsiz eşleşme yok.", checked="Eşleşmeleri kontrol ettim", apply_rev="Yamayı uygula",
        apply_keep="Uygula, düzenlemelerimi koru", conflicts="Düzenlemelerinle çakışanlar", preserved="Seçimin/düzenlemen olarak korunanlar",
        if_fall="Test düşerse:", suggest_fix="Düzeltme öner", apply_fix="Öneriyi uygula",
        mcp_call="Aynı düzeltme, Kiro ajanı için sketch-world MCP çağrısı olarak (Studio ajanı çalıştırmaz):",
        retest="Sonra testi yeniden başlat.",
        view_render="Unreal görüntüsü", view_video="RL videosu", view_editor="Editör görüntüsü", view_plot="Test haritası",
        render_btn="Unreal'da göster (~30 s, pencere açılır)", editor_btn="Unreal Editor'de göster", play_btn="Kendin oyna",
        video_btn="Karakterin gözünden video (~45 s, pencere açılır)", need_world="Önce dünyayı oluştur.",
        empty_view="Henüz bir şey yok.", render_caption="Unreal Engine 5.8 — motorun kendi görüntüsü (perspektif)",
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
    rev_overlay: str = ""
    rev_ops: list[str] = []
    rev_planned: bool = False
    ambiguous: list[dict[str, str]] = []
    matches_checked: bool = False
    conflicts: list[str] = []
    preserved: list[str] = []
    fix_text: str = ""
    fix_call: str = ""
    timeline_items: list[dict[str, str]] = []
    log: list[dict[str, str]] = []
    zoom: str = ""

    @rx.var
    def current_step(self) -> int:
        """0 Draw, 1 Interpret, 2 World, 3 Playtest, 4 Revise: derived from what exists."""
        if not self.drawing:
            return 0
        if not self.overlay:
            return 1
        if self.world_rev == 0:
            return 2
        return 3 if self.tested_rev != self.world_rev else 4

    @rx.var
    def unconfirmed(self) -> int:
        return len(self.confirm_items)

    @rx.var
    def apply_blocked(self) -> bool:
        return (len(self.ambiguous) > 0 and not self.matches_checked) or self.busy != ""

    # ---------- helpers ----------
    def _sess(self):
        if not self.sid:
            self.sid = P.Session().id
        return P.Session(self.sid)

    def _refresh(self, sess):
        self.log = [dict(time=time.strftime("%H:%M:%S", time.localtime(x["t"])), kind=x["kind"], text=x["text"]) for x in sess.read_log()][::-1]
        en, tr = P.timeline(sess, "en"), P.timeline(sess, "tr")
        self.timeline_items = [dict(revision=a["revision"], en=a["badge"], tr=b["badge"], cls=a["cls"]) for a, b in zip(en, tr)]

    def _load_scene(self, sess):
        scene = P._scene(sess)
        world = P.STORE.effective(P.world_name(sess)) if self.world_rev > 0 and P.world_name(sess) in P.STORE.list() else scene
        self.entities = [dict(id=e["id"], type_en=TYPE["en"].get(e["type"], e["type"]), type_tr=TYPE["tr"].get(e["type"], e["type"]),
                              flag="?" if e.get("needs_confirmation") else "") for e in world["entities"]]
        r = scene.get("route_m") or []
        self.route_info = f"{len(r)}" if r else "0"
        self.overlay = publish(sess.id, sess.path("overlay.png"))
        built = self.world_rev > 0
        groups = P.variant_groups(scene)
        self.choice_types = [g["type"] for g in groups]
        self.choice_current = {g["type"]: g["current"] for g in groups}
        self.choice_ids = {g["type"]: ", ".join(g["ids"]) for g in groups}
        self.confirm_items = [dict(id=c["id"], type_en=TYPE["en"].get(c["type"], c["type"]), type_tr=TYPE["tr"].get(c["type"], c["type"]),
                                   reason=c["reason"], changeable="1" if c["type"] in P.CHANGEABLE_TYPES and not built else "")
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
                         size=" × ".join(f"{v:.1f}" for v in e["size_m"][:2]) + " m", height=f"{e['size_m'][2]:.1f} m",
                         building="1" if e["type"] in ("house", "tower") else "", yaw=f"{e.get('yaw_deg', 0):.1f}°",
                         material=e["material_type"], variant=e.get("variant", "") or "standard", provenance=prov_text or "–",
                         geo_en=geometry_text(e, "en"), geo_tr=geometry_text(e, "tr"),
                         flag=e.get("confirmation_reason", "") if e.get("needs_confirmation") else "",
                         sugg=f"{sugg['height_m']:.1f} m ('{sugg['note_text']}', {sugg['distance_m']} m)" if sugg else "")
        self.overlay = publish(sess.id, P.select_overlay(sess, self.selected))

    def _reset_after_drawing(self):
        for k, v in dict(overlay="", entities=[], selected="", insp={}, route_info="", world_rev=0, tested_rev=0, bridge_en="", bridge_tr="",
                         choice_types=[], choice_current={}, choice_ids={}, confirm_items=[], render="", job="", phase="", progress=0, results_en=[], results_tr=[], plot="",
                         video="", video_note="", editor_img="", editor_note="", play_note="", rev_overlay="", rev_ops=[], rev_planned=False,
                         ambiguous=[], matches_checked=False, conflicts=[], preserved=[], fix_text="", fix_call="", timeline_items=[],
                         error="", scale_note="", view_tab="render").items():
            setattr(self, k, v)

    def _bridge(self, info):
        bc = info.get("bridge_checks") or info.get("bridge_checks_after") or []
        self.bridge_en = "; ".join(f"{c['bridge']}: {c['bridge_length_m']:.1f} m bridge, {c['river_width_m']:.1f} m river — "
                                   + ("reaches both banks" if c["reaches_both_banks"] else "does not reach a bank") + " (2D precheck)" for c in bc)
        self.bridge_tr = "; ".join(f"{c['bridge']}: {c['bridge_length_m']:.1f} m köprü, {c['river_width_m']:.1f} m nehir — "
                                   + ("iki kıyıya ulaşıyor" if c["reaches_both_banks"] else "kıyıya ulaşmıyor") + " (2D ön kontrol)" for c in bc)

    def _new_world_rev(self, sess, r):
        self.world_rev = r["new_revision"]; self._bridge(r); self.results_en = []; self.results_tr = []; self.plot = ""
        self._load_scene(sess)

    # ---------- page ----------
    @rx.event(background=True)
    async def check_editor(self):
        ok, reason = await asyncio.to_thread(P.editor_status)
        async with self:
            self.editor_ok, self.editor_reason = ok, reason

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

    @rx.event
    def example(self, name: str):
        sess = P.Session(); self.sid = sess.id
        self._use(sess, P.EXAMPLES[name])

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
            self.overlay = publish(sess.id, sess.path("overlay.png"))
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
            try:
                world = [float(self.width_m.replace(",", ".")), float(self.height_m.replace(",", "."))]
            except ValueError:
                self.busy = ""; self.error = "Width and height must be numbers in meters." if self.lang == "en" else \
                    "Genişlik ve yükseklik metre cinsinden sayı olmalı."
                return
        try:
            await asyncio.to_thread(P.interpret, sess, sess.path("drawing.png"), world, mode)
            async with self:
                self.world_rev = 0; self.tested_rev = 0; self.selected = ""; self.results_en = []; self.results_tr = []
                self.plot = ""; self.render = ""; self._load_scene(sess)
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
    def confirm_height(self):
        sess = self._sess()
        try:
            P.confirm_height(sess, self.selected); self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    # ---------- 3. world ----------
    @rx.event
    def build_world(self):
        sess = self._sess()
        try:
            info = P.create_world(sess); self.world_rev = info["revision"]; self.tested_rev = 0; self._bridge(info)
            self.results_en = []; self.results_tr = []; self.plot = ""; self.render = ""; self.editor_img = ""
            self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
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
    def roof_stone(self):
        sess = self._sess()
        try:
            P.manual_edit(sess, "house_1", "stone"); self._inspect(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    # ---------- 4. playtest ----------
    @rx.event(background=True)
    async def playtest(self):
        async with self:
            self.busy = "playtest"; self.error = ""; self.results_en = []; self.results_tr = []; self.plot = ""; sess = self._sess()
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
                if not self.render and not self.editor_img:
                    self.view_tab = "plot"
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

    @rx.event(background=True)
    async def plan(self, path: str):
        async with self:
            self.busy = "revision"; self.error = ""; sess = self._sess(); world = [float(self.width_m), float(self.height_m)]; mode = self.mode
            self.matches_checked = False
        try:
            ops, _ = await asyncio.to_thread(P.plan_revision, sess, path, world, mode)
            plan = P.revision_plan(sess)
            async with self:
                self.rev_ops = [self._op_text(o) for o in ops]
                self.rev_planned = True
                self.ambiguous = [dict(new=m["new_extraction_id"], old=m["old_id"], cost=f"{m['cost']:.2f}",
                                       margin="–" if m["margin"] is None else f"{m['margin']:.2f}") for m in plan["ambiguous"]]
                self.conflicts = [f"{c['entity']}.{c['property']}: {c['user_value']} → {c['patch_value']}" for c in plan["conflicts"]]
                self.preserved = [f"{eid}.{p} ({src})" for eid, props in plan["preserved"].items() for p, src in props.items()]
                self.rev_overlay = publish(sess.id, sess.path("revision_overlay.png"))
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    @staticmethod
    def _op_text(o):
        if o["op"] == "update":
            return f"{o['id']}: " + ", ".join(f"{k} → {json.dumps(v) if len(json.dumps(v)) < 60 else '…'}" for k, v in o["set"].items())
        return f"{o['op']}: {o.get('id') or o['entity']['id']}"

    def _apply(self, on_conflict):
        sess = self._sess()
        r = P.apply_revision(sess, on_conflict)
        if r["applied"]:
            self._new_world_rev(sess, r); self.rev_planned = False; self.rev_ops = []; self.ambiguous = []; self.conflicts = []
        else:
            self.error = r.get("reason") or "patch not applied"
        self._refresh(sess)

    @rx.event
    def apply_rev(self): self._apply("fail")
    @rx.event
    def apply_rev_keep(self): self._apply("keep_user")

    @rx.event
    def suggest_fix(self):
        sess = self._sess(); ops, c = P.suggest_bridge_fix(sess)
        if ops:
            self.fix_text = (f"{ops[0]['id']} → {ops[0]['set']['size_m'][0]:.1f} m (river {c['river_width_m']:.1f} m + 5 m)" if self.lang == "en" else
                             f"Köprüyü {ops[0]['set']['size_m'][0]:.1f} m yap (nehir {c['river_width_m']:.1f} m + 5 m pay)")
            self.fix_call = P.mcp_fix_call(sess, ops)
        else:
            self.fix_text = "No bridge" if self.lang == "en" else "Köprü yok"; self.fix_call = ""

    @rx.event
    def apply_fix(self):
        sess = self._sess(); ops, _ = P.suggest_bridge_fix(sess)
        if ops:
            r = P.apply_ops(sess, ops)
            if r["applied"]:
                self._new_world_rev(sess, r); self.fix_text = ""; self.fix_call = ""
        self._refresh(sess)

    @rx.event
    def open_zoom(self, path: str): self.zoom = path
    @rx.event
    def close_zoom(self): self.zoom = ""


# ---------------- UI ----------------
def L(key):
    """The visible label for the current language."""
    return rx.cond(S.lang == "tr", T["tr"][key], T["en"][key])


def LV(item, en="en", tr="tr"):
    return rx.cond(S.lang == "tr", item[tr], item[en])


def bolt():
    return rx.box(class_name="bolt")


def header():
    return rx.hstack(
        rx.hstack(bolt(), rx.vstack(rx.text("Sketch World Studio", class_name="serif", size="6", weight="bold", color="var(--green)"),
                                    rx.text(L("tagline"), size="2", color="var(--muted)"), spacing="0"), spacing="3", align="center"),
        rx.spacer(),
        rx.hstack(*[rx.box(t, class_name="pill") for t in ("Gemma 4", "SAM 3.1", "CV", "Unreal 5.8", "PPO", "Kiro MCP")], spacing="2", wrap="wrap"),
        rx.segmented_control.root(rx.segmented_control.item("EN", value="en"), rx.segmented_control.item("TR", value="tr"),
                                  value=S.lang, on_change=S.set_lang, size="1", id="lang"),
        width="100%", align="center", padding="12px 20px", border_bottom="1px solid var(--line)", background="var(--card)", spacing="4")


def stepper():
    def item(i, key):
        cls = rx.cond(S.current_step == i, "stepitem current", rx.cond(S.current_step > i, "stepitem done", "stepitem"))
        return rx.hstack(rx.box(rx.cond(S.current_step > i, "✓", str(i + 1)), class_name="stepdot"), rx.text(L(key), weight="bold", size="2"),
                         class_name=cls, align="center", spacing="2")
    parts = []
    for i, k in enumerate(STEPS):
        if i:
            parts.append(rx.box(class_name="stepline"))
        parts.append(item(i, k))
    return rx.hstack(*parts, align="center", spacing="2", padding="10px 20px", width="100%", class_name="stepper")


def figure(path, caption, max_h="420px"):
    return rx.cond(path != "", rx.vstack(
        rx.box(rx.image(src=rx.get_upload_url(path), max_height=max_h, object_fit="contain", width="100%"), class_name="figure",
               on_click=S.open_zoom(path)),
        rx.text(caption, size="1", color="var(--muted)"), spacing="1", width="100%"))


def busy_btn(label, handler, key, disabled=None, **kw):
    return rx.button(rx.cond(S.busy == key, rx.hstack(rx.spinner(size="2"), rx.text(L("working"))), rx.text(label)),
                     on_click=handler, disabled=S.busy != "" if disabled is None else disabled, **kw)


def card(title_key, body, sub_key=None, step=None, **kw):
    cls = "card" if step is None else rx.cond(S.current_step == step, "card current", rx.cond(S.current_step < step, "card locked", "card"))
    sub = [rx.text(L(sub_key), size="1", color="var(--muted)")] if sub_key else []
    return rx.box(rx.text(L(title_key), class_name="serif", size="4", weight="bold"), *sub,
                  rx.box(class_name="stitch"), rx.box(body, padding_top="8px"), class_name=cls, **kw)


# ----- left: drawing, overlay, objects -----
def entity_row(e):
    return rx.hstack(rx.text(e["id"], weight="bold", size="2"), rx.text(LV(e, "type_en", "type_tr"), size="1", color="var(--muted)"),
                     rx.spacer(), rx.cond(e["flag"] != "", rx.badge("?", color_scheme="orange", size="1")),
                     class_name=rx.cond(S.selected == e["id"], "entrow selected", "entrow"), on_click=S.select(e["id"]), width="100%",
                     align="center", id="ent-" + e["id"])


def left():
    return rx.vstack(
        card("step_draw", rx.vstack(
            rx.upload(rx.vstack(rx.text(L("drop"), weight="bold", size="2"), rx.text(L("drop_hint"), size="1", color="var(--muted)"),
                                align="center", spacing="1"),
                      id="drawing", accept={"image/*": [".png", ".jpg", ".jpeg", ".webp"]}, max_files=1, multiple=False,
                      border="2px dashed #c9bfa9", border_radius="12px", padding="12px", width="100%", background="#fbf8f1"),
            rx.button(L("upload"), on_click=S.upload(rx.upload_files(upload_id="drawing")), variant="soft", width="100%", size="1"),
            rx.text(L("or_example"), size="1", color="var(--muted)"),
            *[rx.button(rx.cond(S.lang == "tr", n, P.EXAMPLE_EN[n]), on_click=S.example(n), variant="outline", size="1", width="100%",
                        class_name="exbtn") for n in P.EXAMPLES],
            spacing="2", width="100%"), step=0),
        rx.cond(S.drawing != "", rx.box(
            rx.cond(S.overlay != "", figure(S.overlay, L("drawing_caption"), "260px"), figure(S.drawing, S.frame_note, "260px")),
            class_name="card", width="100%")),
        rx.cond(S.entities.length() > 0, card("objects", rx.vstack(
            rx.text(L("objects_hint"), size="1", color="var(--muted)"),
            rx.foreach(S.entities, entity_row), spacing="1", width="100%"))),
        spacing="3", width="100%")


# ----- center: world view + step panels -----
def view_button(label_key, handler, key, disabled, **kw):
    return busy_btn(L(label_key), handler, key, disabled=disabled, size="2", **kw)


def world_view():
    no_world = S.world_rev == 0
    return rx.box(
        rx.hstack(
            rx.segmented_control.root(rx.segmented_control.item(L("view_render"), value="render"), rx.segmented_control.item(L("view_video"), value="video"),
                                      rx.segmented_control.item(L("view_editor"), value="editor"), rx.segmented_control.item(L("view_plot"), value="plot"),
                                      value=S.view_tab, on_change=S.set_tab, size="1", id="viewtabs"),
            rx.spacer(),
            view_button("render_btn", S.do_render, "render", no_world | (S.busy != ""), variant="soft"),
            view_button("editor_btn", S.editor_show, "editor", no_world | (S.busy != "") | ~S.editor_ok, variant="soft"),
            rx.button(L("play_btn"), on_click=S.play, disabled=no_world | (S.busy != ""), variant="soft", size="2"),
            view_button("video_btn", S.record_video, "video", no_world | (S.busy != ""), variant="soft"),
            width="100%", align="center", wrap="wrap", spacing="2"),
        rx.hstack(
            rx.cond(no_world, rx.text("⚠ ", L("need_world"), size="1", color="var(--muted)")),
            rx.cond(~S.editor_ok, rx.hstack(rx.text("⚠ ", L("editor_btn"), ": ", rx.cond(S.editor_reason != "", S.editor_reason, L("editor_checking")),
                                                    size="1", color="#a86400", id="editor-reason"),
                                            rx.link(L("recheck"), on_click=S.check_editor, size="1"), spacing="2")),
            rx.cond(S.play_note != "", rx.text(L("play_note"), " (", S.play_note, ")", size="1", color="var(--muted)")),
            spacing="4", wrap="wrap", margin_top="4px"),
        rx.box(
            rx.match(S.view_tab,
                     ("render", rx.cond(S.render != "", figure(S.render, L("render_caption"), "600px"), rx.text(L("empty_view"), class_name="empty"))),
                     ("video", rx.cond(S.video != "", rx.vstack(
                         rx.video(src=rx.get_upload_url(S.video), controls=True, muted=True, loop=True, playing=True, width="100%", height="auto",
                                  class_name="figure"),
                         rx.text(L("video_caption"), S.video_note, size="1", color="var(--muted)"), spacing="1", width="100%"),
                         rx.text(L("empty_view"), class_name="empty"))),
                     ("editor", rx.cond(S.editor_img != "", figure(S.editor_img, rx.text(L("editor_caption"), S.editor_note), "600px"),
                                        rx.text(L("empty_view"), class_name="empty"))),
                     rx.cond(S.plot != "", figure(S.plot, L("plot_caption"), "600px"), rx.text(L("empty_view"), class_name="empty"))),
            margin_top="10px", min_height="320px", class_name="viewport"),
        class_name="card", width="100%")


def interpret_panel():
    return card("interpret_title", rx.vstack(
        rx.hstack(
            rx.vstack(rx.text(L("world_size"), size="1", weight="bold"),
                      rx.hstack(rx.input(value=S.width_m, on_change=S.set_w, width="64px", size="1"), rx.text("×"),
                                rx.input(value=S.height_m, on_change=S.set_h, width="64px", size="1"),
                                busy_btn(L("gemma"), S.read_scale, "gemma", variant="soft", size="1"), align="center"),
                      rx.cond(S.scale_note != "", rx.text(L("note_on_drawing"), rx.code(S.scale_note), size="1")), spacing="1"),
            rx.vstack(rx.text(L("method"), size="1", weight="bold"),
                      rx.segmented_control.root(rx.segmented_control.item(L("cv"), value="cv"), rx.segmented_control.item(L("hybrid"), value="hybrid"),
                                                value=S.mode, on_change=S.set_mode, size="1"), spacing="1"),
            spacing="4", wrap="wrap", align="end"),
        rx.hstack(busy_btn(L("interpret_btn"), S.interpret, "interpret", disabled=(S.drawing == "") | (S.busy != ""), size="2"),
                  busy_btn(L("notes_btn"), S.read_notes, "notes", disabled=(S.overlay == "") | (S.busy != ""), size="1", variant="outline"),
                  spacing="3", align="center", wrap="wrap"),
        rx.text(L("notes_hint"), size="1", color="var(--muted)"),
        spacing="3", width="100%"), "interpret_sub", step=1)


def choice_group(t):
    """One box per type with look variants (static: the variant enum is fixed by the contract); shown only if the type is present."""
    cur = S.choice_current[t]
    cards = []
    for v in P.VARIANTS[t]:
        thumb = P.thumb_name(t, v)
        img = rx.image(src=f"/variants/{thumb}", width="64px", height="64px", class_name="thumb") if (P.VARIANT_THUMBS / thumb).exists() \
            else rx.box("no preview", class_name="thumb nothumb")
        cards.append(rx.box(img, rx.text(rx.cond(S.lang == "tr", VARIANT_LABEL["tr"][v], VARIANT_LABEL["en"][v]), size="1",
                                          weight=rx.cond(cur == v, "bold", "regular")),
                            class_name=rx.cond(cur == v, "vcard selected", "vcard"), on_click=S.choose(t, v), id=f"card-{t}-{v}"))
    std = rx.tooltip(rx.button(L("standard"), on_click=S.choose(t, ""), size="1", variant=rx.cond(cur == "", "solid", "outline"),
                               disabled=(S.world_rev > 0) | (S.busy != ""), class_name="stdbtn", id=f"std-{t}"),
                     content=rx.cond(S.world_rev > 0, L("standard_after"), L("standard")))
    return rx.cond(S.choice_types.contains(t), rx.box(
        rx.hstack(rx.text(rx.cond(S.lang == "tr", TYPE["tr"][t].capitalize(), TYPE["en"][t].capitalize()), weight="bold", size="2"),
                  rx.text(S.choice_ids[t], size="1", color="var(--muted)"), std, spacing="2", align="center"),
        rx.hstack(*cards, spacing="1", margin_top="4px"), class_name="choicegroup", id=f"group-{t}"))


def confirm_row(c):
    return rx.hstack(
        rx.vstack(rx.hstack(rx.link(c["id"], on_click=S.select(c["id"]), weight="bold", size="2"),
                            rx.text(LV(c, "type_en", "type_tr"), size="1", color="var(--muted)"), spacing="2"),
                  rx.text(c["reason"], size="1", color="#a86400"), spacing="0", flex="1"),
        rx.button(L("confirm_btn"), on_click=S.confirm(c["id"]), size="1", variant="soft", id="confirm-" + c["id"]),
        rx.cond(c["changeable"] == "1",
                rx.select(P.CHANGEABLE_TYPES, placeholder=L("change_type"), on_change=lambda v: S.change_type(c["id"], v), size="1"),
                rx.tooltip(rx.button(L("change_type"), size="1", variant="outline", disabled=True), content=L("type_locked"))),
        rx.button(L("delete_btn"), on_click=S.remove(c["id"]), size="1", variant="ghost", color_scheme="red", disabled=S.world_rev > 0),
        class_name="confirmrow", width="100%", align="center", spacing="2")


def world_panel():
    return card("world_title", rx.vstack(
        rx.text(L("choices"), weight="bold", size="2"), rx.text(L("choices_hint"), size="1", color="var(--muted)"),
        rx.flex(*[choice_group(t) for t in P.VARIANTS], wrap="wrap", gap="8px", width="100%", id="choices"),
        rx.box(class_name="stitch", width="100%"),
        rx.text(L("confirm_title"), weight="bold", size="2"),
        rx.cond(S.confirm_items.length() == 0, rx.text(L("confirm_none"), size="1", color="var(--muted)"),
                rx.vstack(rx.foreach(S.confirm_items, confirm_row), width="100%", spacing="1", id="confirmations")),
        rx.box(class_name="stitch", width="100%"),
        rx.hstack(rx.button(L("build_btn"), on_click=S.build_world, size="2", disabled=(S.overlay == "") | (S.busy != "")),
                  rx.cond(S.unconfirmed > 0, rx.text(S.unconfirmed, L("unconfirmed"), size="1", color="#a86400", id="unconfirmed")),
                  rx.cond(S.world_rev > 0, rx.hstack(rx.text(L("revision"), class_name="metric-label"), rx.text("r", S.world_rev, class_name="metric"),
                                                     spacing="1", align="baseline")),
                  spacing="3", align="center", wrap="wrap"),
        rx.cond(S.world_rev > 0, rx.text(rx.cond(S.lang == "tr", S.bridge_tr, S.bridge_en), size="1")),
        spacing="2", width="100%"), "world_sub", step=2, grid_column="span 2")


def result_row(r):
    return rx.table.row(rx.table.cell(r["controller"]), rx.table.cell(rx.text(r["kn"], class_name="res-" + r["result"])), rx.table.cell(r["sim"]),
                        rx.table.cell(r["falls"]), rx.table.cell(r["crossed"]), rx.table.cell(r["jumps"]))


def results_table(rows, lang):
    return rx.table.root(rx.table.header(rx.table.row(*[rx.table.column_header_cell(h) for h in T[lang]["cols"]])),
                         rx.table.body(rx.foreach(rows, result_row)), variant="surface", size="1")


def test_panel():
    return card("test_title", rx.vstack(
        rx.hstack(rx.text(L("tester"), size="1", weight="bold"),
                  rx.segmented_control.root(rx.segmented_control.item(L("walking"), value="both"), rx.segmented_control.item(L("jumping"), value="both_jump"),
                                            value=S.tester, on_change=S.set_tester, size="1", id="tester"), spacing="2", align="center"),
        rx.hstack(busy_btn(L("test_btn"), S.playtest, "playtest", disabled=(S.world_rev == 0) | (S.busy != ""), size="2"),
                  rx.cond(S.busy == "playtest", rx.hstack(rx.text(S.phase, size="1"), rx.progress(value=S.progress, width="140px"), align="center")),
                  spacing="3", align="center"),
        rx.cond(S.results_en.length() > 0, rx.box(rx.cond(S.lang == "tr", results_table(S.results_tr, "tr"), results_table(S.results_en, "en")),
                                                   overflow_x="auto", width="100%", id="results")),
        rx.text(L("test_note"), size="1", color="var(--muted)"),
        spacing="2", width="100%"), "test_sub", step=3)


def ambiguous_row(m):
    return rx.text("• ", m["new"], " → ", m["old"], " (cost ", m["cost"], " m, margin ", m["margin"], " m)", size="1")


def revise_panel():
    return card("rev_title", rx.vstack(
        rx.hstack(
            rx.upload(rx.text(L("rev_drop"), size="1"), id="rev", accept={"image/*": [".png", ".jpg", ".jpeg", ".webp"]}, max_files=1,
                      border="2px dashed #c9bfa9", border_radius="10px", padding="8px 12px", background="#fbf8f1"),
            rx.button(L("compare"), on_click=S.upload_rev(rx.upload_files(upload_id="rev")), variant="soft", size="1",
                      disabled=(S.busy != "") | (S.world_rev == 0)),
            rx.cond(S.busy == "revision", rx.spinner()), spacing="2", align="center", wrap="wrap"),
        rx.hstack(*[rx.button(rx.cond(S.lang == "tr", T["tr"]["example"] + n, T["en"]["example"] + P.EXAMPLE_EN[n]), on_click=S.plan_example(n),
                              variant="outline", size="1",
                              disabled=(S.busy != "") | (S.world_rev == 0)) for n in P.REV_EXAMPLES], spacing="2", wrap="wrap"),
        rx.cond(S.rev_planned, rx.vstack(
            rx.text(L("changes"), weight="bold", size="2"),
            rx.cond(S.rev_ops.length() == 0, rx.text(L("no_changes"), size="1"), rx.foreach(S.rev_ops, lambda o: rx.text("• ", o, size="1"))),
            rx.cond(S.ambiguous.length() > 0,
                    rx.vstack(rx.text(L("ambiguous"), weight="bold", size="1", color="#a86400"), rx.foreach(S.ambiguous, ambiguous_row),
                              rx.checkbox(L("checked"), checked=S.matches_checked, on_change=S.set_checked, size="1", id="matches-checked"),
                              spacing="1", id="ambiguous"),
                    rx.text(L("no_ambiguous"), size="1", color="var(--muted)", id="no-ambiguous")),
            rx.cond(S.preserved.length() > 0, rx.text(L("preserved"), ": ", S.preserved.join(", "), size="1", id="preserved")),
            rx.cond(S.conflicts.length() > 0, rx.text(L("conflicts"), ": ", S.conflicts.join("; "), size="1", color="var(--red)")),
            rx.hstack(rx.button(L("apply_rev"), on_click=S.apply_rev, size="2", disabled=S.apply_blocked | (S.conflicts.length() > 0)),
                      rx.cond(S.conflicts.length() > 0, rx.button(L("apply_keep"), on_click=S.apply_rev_keep, size="2", variant="soft",
                                                                  disabled=S.apply_blocked)), spacing="2"),
            rx.box(figure(S.rev_overlay, "", "180px"), width="60%"),
            spacing="1", width="100%")),
        rx.box(class_name="stitch", width="100%"),
        rx.text(L("if_fall"), size="1", weight="bold"),
        rx.hstack(rx.button(L("suggest_fix"), on_click=S.suggest_fix, variant="soft", size="1", disabled=S.world_rev == 0),
                  rx.button(L("apply_fix"), on_click=S.apply_fix, variant="outline", size="1", disabled=S.fix_text == ""), spacing="2"),
        rx.cond(S.fix_text != "", rx.text(S.fix_text, size="1")),
        rx.cond(S.fix_call != "", rx.vstack(rx.text(L("mcp_call"), size="1", color="var(--muted)"), rx.code(S.fix_call, size="1", class_name="mcpcall"),
                                            spacing="1", width="100%")),
        rx.text(L("retest"), size="1", color="var(--muted)"),
        spacing="2", width="100%"), "rev_sub", step=4)


def center():
    return rx.vstack(world_view(), rx.grid(interpret_panel(), test_panel(), world_panel(), revise_panel(), columns="2", spacing="3", width="100%"),
                     spacing="3", width="100%", min_width="0")


# ----- right: inspector + notebook -----
def field(label_key, value):
    return rx.hstack(rx.text(L(label_key), size="1", color="var(--muted)", width="78px"), rx.text(value, size="2"), spacing="2", align="start")


def inspector():
    i = S.insp
    return card("inspector", rx.cond(
        S.selected == "", rx.text(L("inspector_empty"), size="1", color="var(--muted)"),
        rx.vstack(
            rx.text(i["id"], weight="bold", size="3"),
            field("type", LV(i, "type_en", "type_tr")), field("size", i["size"]),
            rx.cond(i["building"] == "1", field("height", i["height"])), field("yaw", i["yaw"]),
            rx.hstack(rx.text(L("material"), size="1", color="var(--muted)", width="78px"),
                      rx.select(MATERIALS, value=i["material"], on_change=S.set_material, size="1"), spacing="2", align="center"),
            field("variant", i["variant"]),
            field("geometry", LV(i, "geo_en", "geo_tr")),
            rx.cond(i["flag"] != "", rx.text(L("flagged"), i["flag"], size="1", color="#a86400")),
            rx.cond(i["sugg"] != "", rx.hstack(rx.text(i["sugg"], size="1"), rx.button(L("confirm_height"), on_click=S.confirm_height, size="1"),
                                               spacing="2", align="center", wrap="wrap")),
            rx.tooltip(rx.text(L("provenance"), ": ", i["provenance"], size="1", color="var(--muted)", class_name="prov"), content=i["provenance"]),
            spacing="1", width="100%", id="inspector")),
        width="100%")


def notebook():
    return rx.box(
        rx.hstack(bolt(), rx.text(L("notebook"), class_name="serif", size="4", weight="bold"), spacing="2", align="center"),
        rx.text(L("notebook_hint"), size="1", color="var(--muted)", margin_bottom="6px"),
        rx.box(class_name="stitch"),
        rx.cond(S.log.length() == 0, rx.text(L("notebook_empty"), size="2", color="var(--muted)", margin_top="10px")),
        rx.foreach(S.log, lambda x: rx.box(rx.hstack(rx.text(x["time"], class_name="logtime"), rx.badge(x["kind"], variant="soft", size="1"), spacing="2"),
                                           rx.text(x["text"], size="1"), class_name="logline")),
        class_name="card", max_height="560px", overflow_y="auto", width="100%")


def right():
    return rx.vstack(inspector(), rx.button(L("quick_edit"), on_click=S.roof_stone, variant="outline", size="1", width="100%",
                                            disabled=S.world_rev == 0), notebook(), spacing="3", width="100%")


def timeline_bar():
    return rx.box(
        rx.hstack(rx.text(L("timeline"), weight="bold", size="2"),
                  rx.cond(S.timeline_items.length() == 0, rx.text(L("timeline_empty"), size="1", color="var(--muted)")),
                  rx.foreach(S.timeline_items, lambda t: rx.hstack(rx.text(t["revision"], weight="bold", size="2"),
                                                                   rx.text(LV(t), size="1"), class_name="tl tl-" + t["cls"], spacing="2",
                                                                   align="center")),
                  spacing="3", align="center", wrap="wrap", id="timeline"),
        class_name="card timeline", margin="0 16px 16px")


def zoom_dialog():
    return rx.dialog.root(rx.dialog.content(rx.image(src=rx.get_upload_url(S.zoom), width="100%"),
                                            rx.dialog.close(rx.button(L("close"), variant="soft", margin_top="10px")),
                                            max_width="96vw", width="96vw", on_pointer_down_outside=S.close_zoom),
                          open=S.zoom != "", on_open_change=lambda _: S.close_zoom())


def index():
    return rx.box(
        header(), stepper(),
        rx.cond(S.error != "", rx.callout(S.error, icon="triangle_alert", color_scheme="red", margin="10px 16px 0")),
        rx.box(rx.box(left()), center(), rx.box(right()), class_name="layout"),
        timeline_bar(), zoom_dialog(), min_height="100vh")


app = rx.App(theme=rx.theme(appearance="light", accent_color="grass", gray_color="sand", radius="large"), stylesheets=["/studio.css"])
app.add_page(index, title="Sketch World Studio", on_load=S.check_editor)
