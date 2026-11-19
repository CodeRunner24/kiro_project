"""Sketch World Studio: paper drawing -> interpreted scene -> Unreal world -> RL playtest -> revision, one screen.

Run:  cd apps/studio;  .venv\\Scripts\\python -m reflex run      (http://localhost:3017)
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
TYPE_TR = dict(terrain="zemin", river="nehir", bridge="köprü", house="ev", forest="orman", road="yol", rock="kaya", fence="çit", lake="göl", tower="kule", hill="tepe")


def publish(sess_id, src):
    """Copy a session file into Reflex's upload dir under a unique name (cache-safe) and return the relative path."""
    d = rx.get_upload_dir() / sess_id; d.mkdir(parents=True, exist_ok=True)
    name = f"{Path(src).stem}_{int(time.time() * 1000)}{Path(src).suffix}"
    shutil.copy(src, d / name)
    return f"{sess_id}/{name}"


class S(rx.State):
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
    route_info: str = ""
    world_rev: int = 0
    bridge_note: str = ""
    render: str = ""
    job: str = ""
    phase: str = ""
    progress: int = 0
    results: list[dict[str, str]] = []
    plot: str = ""
    video: str = ""
    video_note: str = ""
    rev_overlay: str = ""
    rev_ops: list[str] = []
    fix_text: str = ""
    log: list[dict[str, str]] = []
    zoom: str = ""

    # ---------- helpers ----------
    def _sess(self):
        if not self.sid:
            self.sid = P.Session().id
        return P.Session(self.sid)

    def _refresh(self, sess):
        self.log = [dict(time=time.strftime("%H:%M:%S", time.localtime(x["t"])), kind=x["kind"], text=x["text"]) for x in sess.read_log()][::-1]

    def _load_scene(self, sess):
        scene = json.loads(sess.path("scene.json").read_text(encoding="utf-8"))
        self.entities = [dict(id=e["id"], type=TYPE_TR.get(e["type"], e["type"]), material=e["material_type"],
                              size=" × ".join(f"{v:.1f}" for v in e["size_m"][:2]) + " m", yaw=f"{e.get('yaw_deg', 0):.1f}°",
                              source=(e.get("provenance", {}).get("geometry", "") or "")[:60],
                              trees=str(len(e.get("tree_points_m", []))) if e["type"] == "forest" else "")
                         for e in scene["entities"] if e["type"] != "terrain"]
        r = scene.get("route_m") or []
        self.route_info = f"{len(r)} nokta" if r else "kırmızı rota yok"
        self.overlay = publish(sess.id, sess.path("overlay.png"))

    def _reset_after_drawing(self):
        for k, v in dict(overlay="", entities=[], route_info="", world_rev=0, bridge_note="", render="", job="", phase="", progress=0,
                         results=[], plot="", video="", video_note="", rev_overlay="", rev_ops=[], fix_text="", error="", scale_note="").items():
            setattr(self, k, v)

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
                self.error = "Gemma'ya ulaşılamadı (Ollama kapalı olabilir). Ölçüyü elle gir."
            else:
                wh = P.parse_scale(parsed.get("dimension_text", ""))
                self.scale_note = parsed.get("dimension_text", "") or "çizimde ölçü notu bulunamadı"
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
                self.busy = ""; self.error = "Genişlik ve yükseklik metre cinsinden sayı olmalı."; return
        try:
            await asyncio.to_thread(P.interpret, sess, sess.path("drawing.png"), world, mode)
            async with self:
                self._load_scene(sess); self.world_rev = 0; self.results = []; self.plot = ""; self.render = ""
        except Exception as e:
            async with self:
                self.error = f"Çizim yorumlanamadı: {e}"
        async with self:
            self.busy = ""; self._refresh(sess)

    @rx.event
    def set_material(self, eid: str, value: str):
        sess = self._sess()
        try:
            P.edit_entity(sess, eid, "material_type", value); self._load_scene(sess)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    @rx.event
    def remove(self, eid: str):
        sess = self._sess()
        try:
            P.edit_entity(sess, eid, "delete", None); self._load_scene(sess)
        except Exception as e:
            self.error = f"{eid} silinemez: {e}"
        self._refresh(sess)

    # ---------- 3. world ----------
    @rx.event
    def build_world(self):
        sess = self._sess()
        try:
            info = P.create_world(sess); self.world_rev = info["revision"]; self._bridge(info)
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    def _bridge(self, info):
        bc = info.get("bridge_checks") or info.get("bridge_checks_after") or []
        self.bridge_note = "; ".join(f"{c['bridge']}: {c['bridge_length_m']:.1f} m köprü, {c['river_width_m']:.1f} m nehir — "
                                     + ("iki kıyıya ulaşıyor" if c["reaches_both_banks"] else "kıyıya ulaşmıyor") + " (2D ön kontrol)" for c in bc)

    @rx.event(background=True)
    async def do_render(self):
        async with self:
            self.busy = "render"; self.error = ""; sess = self._sess(); label = f"r{self.world_rev}"
        try:
            png = await asyncio.to_thread(P.render, sess, label)
            async with self:
                self.render = publish(sess.id, png)
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    @rx.event
    def roof_stone(self):
        sess = self._sess()
        try:
            P.manual_edit(sess, "house_1", "stone")
        except Exception as e:
            self.error = str(e)
        self._refresh(sess)

    # ---------- 4. playtest ----------
    @rx.event(background=True)
    async def playtest(self):
        async with self:
            self.busy = "playtest"; self.error = ""; self.results = []; self.plot = ""; sess = self._sess()
            try:
                self.job = P.start_playtest(sess)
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
                self.results = [dict(controller=("PPO (öğrenilmiş)" if r["controller"].startswith("ppo") else "Referans (elle yazılmış, RL değil)")
                                     + (" + zıplama" if r["controller"].endswith("_jump") else ""),
                                     result=r["result"], sim=f"{r['simulation_s']:.1f} s", floors=" → ".join(r["floor_sequence"]) or "–",
                                     crossed="evet" if any(c["crossed"] for c in r["bridge_crossings"]) else "hayır")
                                for r in st["result"]["results"]]
                self.plot = publish(sess.id, st["files"]["plot"])
            else:
                self.error = st.get("message", "test başarısız")
            self.busy = ""; self._refresh(sess)

    @rx.event(background=True)
    async def record_video(self):
        async with self:
            self.busy = "video"; self.error = ""; sess = self._sess()
        try:
            mp4, info = await asyncio.to_thread(P.record_video, sess)
            async with self:
                self.video = publish(sess.id, mp4)
                self.video_note = (f"r{info.get('revision')} · PPO · {info.get('result')} · {info.get('simulation_s')} s oyun süresi · "
                                   f"{info.get('frames')} kare · tek koşu (seed 0)")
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

    @rx.event(background=True)
    async def plan(self, path: str):
        async with self:
            self.busy = "revision"; self.error = ""; sess = self._sess(); world = [float(self.width_m), float(self.height_m)]; mode = self.mode
        try:
            ops, _ = await asyncio.to_thread(P.plan_revision, sess, path, world, mode)
            async with self:
                self.rev_ops = [self._op_text(o) for o in ops] or ["Değişiklik yok: iki çizim aynı dünyayı tarif ediyor."]
                self.rev_overlay = publish(sess.id, sess.path("revision_overlay.png"))
        except Exception as e:
            async with self:
                self.error = str(e)
        async with self:
            self.busy = ""; self._refresh(sess)

    @staticmethod
    def _op_text(o):
        if o["op"] == "update":
            return f"{o['id']}: " + ", ".join(f"{k} → {v}" for k, v in o["set"].items())
        return f"{o['op']}: {o.get('id') or o['entity']['id']}"

    @rx.event
    def apply_rev(self):
        sess = self._sess()
        r = P.apply_revision(sess)
        if r["applied"]:
            self.world_rev = r["new_revision"]; self._bridge(r); self.results = []; self.plot = ""
        else:
            self.error = r.get("reason") or "Yama uygulanmadı"
        self._refresh(sess)

    @rx.event
    def suggest_fix(self):
        sess = self._sess(); ops, c = P.suggest_bridge_fix(sess)
        self.fix_text = (f"Köprüyü {ops[0]['set']['size_m'][0]:.1f} m yap (nehir {c['river_width_m']:.1f} m + 5 m pay)" if ops else "Köprü yok")

    @rx.event
    def apply_fix(self):
        sess = self._sess(); ops, _ = P.suggest_bridge_fix(sess)
        if ops:
            r = P.apply_ops(sess, ops)
            if r["applied"]:
                self.world_rev = r["new_revision"]; self._bridge(r); self.results = []; self.plot = ""; self.fix_text = ""
        self._refresh(sess)

    @rx.event
    def open_zoom(self, path: str): self.zoom = path
    @rx.event
    def close_zoom(self): self.zoom = ""


# ---------------- UI ----------------
def bolt():
    return rx.box(class_name="bolt")


def header():
    return rx.hstack(
        rx.hstack(bolt(), rx.vstack(rx.text("Sketch World Studio", class_name="serif", size="7", weight="bold", color="var(--green)"),
                                    rx.text("Kâğıttaki çizimden oynanabilir Unreal dünyasına — ve gerçek fizikle sına.", size="2", color="var(--muted)"),
                                    spacing="0"), bolt(), spacing="3", align="center"),
        rx.spacer(),
        rx.hstack(*[rx.box(t, class_name="pill") for t in ("Gemma 4", "SAM 3.1", "CV", "Unreal 5.8", "PPO", "Kiro MCP")], spacing="2", wrap="wrap"),
        width="100%", align="center", padding="18px 28px", border_bottom="1px solid var(--line)", background="var(--card)")


def step(n, title, subtitle, body, enabled=True):
    return rx.box(
        rx.hstack(rx.box(str(n), class_name="stepnum"),
                  rx.vstack(rx.text(title, class_name="serif", size="5", weight="bold"), rx.text(subtitle, size="2", color="var(--muted)"), spacing="0"),
                  spacing="3", align="center", margin_bottom="12px"),
        rx.box(class_name="stitch"), rx.box(body, padding_top="14px"),
        class_name=rx.cond(enabled, "card", "card locked"), width="100%")


def figure(path, caption, max_h="420px"):
    return rx.cond(path != "", rx.vstack(
        rx.box(rx.image(src=rx.get_upload_url(path), max_height=max_h, object_fit="contain", width="100%"), class_name="figure",
               on_click=S.open_zoom(path)),
        rx.text(caption, size="1", color="var(--muted)"), spacing="1", width="100%"))


def busy_btn(label, handler, key, disabled=None, **kw):
    return rx.button(rx.cond(S.busy == key, rx.hstack(rx.spinner(size="2"), rx.text("çalışıyor…")), rx.text(label)),
                     on_click=handler, disabled=S.busy != "" if disabled is None else disabled, **kw)


def drawing_step():
    return step(1, "Çizim", "Kâğıt fotoğrafı yükle ya da hazır bir krokiyle başla.", rx.hstack(
        rx.vstack(
            rx.upload(rx.vstack(rx.text("Fotoğrafı buraya bırak", weight="bold"), rx.text("JPG / PNG · kırmızı kalemle rota, köşede “WORLD: 60 m x 40 m”", size="1", color="var(--muted)"),
                                align="center", spacing="1"),
                      id="drawing", accept={"image/*": [".png", ".jpg", ".jpeg", ".webp"]}, max_files=1, multiple=False,
                      border="2px dashed #c9bfa9", border_radius="12px", padding="22px", width="100%", background="#fbf8f1"),
            rx.button("Yükle", on_click=S.upload(rx.upload_files(upload_id="drawing")), variant="soft", width="100%"),
            rx.text("ya da örnek:", size="1", color="var(--muted)"),
            *[rx.button(n, on_click=S.example(n), variant="outline", size="1", width="100%") for n in P.EXAMPLES],
            width="300px", spacing="2"),
        rx.box(figure(S.drawing, S.frame_note, "460px"), flex="1"), spacing="5", align="start", width="100%"))


def entity_row(e):
    return rx.table.row(
        rx.table.cell(rx.text(e["id"], weight="bold")), rx.table.cell(e["type"]), rx.table.cell(e["size"]), rx.table.cell(e["yaw"]),
        rx.table.cell(rx.select(MATERIALS, value=e["material"], on_change=lambda v: S.set_material(e["id"], v), size="1")),
        rx.table.cell(rx.text(e["trees"])), rx.table.cell(rx.text(e["source"], size="1", color="var(--muted)")),
        rx.table.cell(rx.icon_button(rx.icon("x", size=14), on_click=S.remove(e["id"]), size="1", variant="ghost", color_scheme="red")))


def interpret_step():
    return step(2, "Yorum", "Gemma ölçü notunu okur; geometri CV ya da SAM 3.1 + Gemma denetimiyle çıkar. Yanlışı burada düzelt.", rx.vstack(
        rx.hstack(
            rx.vstack(rx.text("Dünya ölçüsü (m)", size="2", weight="bold"),
                      rx.hstack(rx.input(value=S.width_m, on_change=S.set_w, width="80px"), rx.text("×"), rx.input(value=S.height_m, on_change=S.set_h, width="80px"),
                                busy_btn("Gemma okusun", S.read_scale, "gemma", variant="soft"), align="center"),
                      rx.cond(S.scale_note != "", rx.text("Çizimdeki not: ", rx.code(S.scale_note), size="2")), spacing="2"),
            rx.spacer(),
            rx.vstack(rx.text("Geometri yöntemi", size="2", weight="bold"),
                      rx.segmented_control.root(rx.segmented_control.item("Hızlı CV · <1 s", value="cv"),
                                                rx.segmented_control.item("Hibrit SAM 3.1 + Gemma · ~40 s", value="hybrid"),
                                                value=S.mode, on_change=S.set_mode), spacing="2"),
            busy_btn("Çizimi yorumla", S.interpret, "interpret", size="3"), width="100%", align="end", spacing="4", wrap="wrap"),
        rx.cond(S.overlay != "", rx.hstack(
            rx.box(figure(S.overlay, rx.text("Sistemin gördüğü: kutular nesneler, pembe çizgi kırmızı rota (", S.route_info, ")")), width="46%"),
            rx.box(rx.table.root(rx.table.header(rx.table.row(*[rx.table.column_header_cell(h) for h in ("id", "tür", "boyut", "açı", "malzeme", "ağaç", "kaynak", "")])),
                                 rx.table.body(rx.foreach(S.entities, entity_row)), size="1", variant="surface"), flex="1", overflow_x="auto"),
            spacing="4", align="start", width="100%")), spacing="4", width="100%"), enabled=S.drawing != "")


def world_step():
    return step(3, "Dünya", "Onaylanan sahne doğrulanır, sürümlü dünyaya dönüşür ve gerçek Unreal'da açılır.", rx.vstack(
        rx.hstack(rx.button("Dünyayı oluştur", on_click=S.build_world, size="3", disabled=(S.overlay == "") | (S.busy != "")),
                  busy_btn("Unreal'da göster (~30 s, pencere açılır)", S.do_render, "render", variant="soft", size="3"),
                  rx.button("Elle düzenle: ev çatısı/malzeme = taş", on_click=S.roof_stone, variant="outline", size="3", disabled=S.world_rev == 0),
                  spacing="3", wrap="wrap"),
        rx.cond(S.world_rev > 0, rx.hstack(rx.vstack(rx.text("revizyon", class_name="metric-label"), rx.text("r", S.world_rev, class_name="metric"), spacing="0"),
                                           rx.text(S.bridge_note, size="2"), spacing="5", align="center")),
        figure(S.render, "Unreal Engine 5.8 — motorun kendi görüntüsü (perspektif)", "520px"), spacing="4", width="100%"), enabled=S.overlay != "")


def result_row(r):
    return rx.table.row(rx.table.cell(r["controller"]), rx.table.cell(rx.text(r["result"], class_name="res-" + r["result"])), rx.table.cell(r["sim"]),
                        rx.table.cell(r["floors"]), rx.table.cell(r["crossed"]))


def test_step():
    return step(4, "Gerçek fizik testi", "Öğrenilmiş PPO karakteri ve elle yazılmış referans, çizdiğin kırmızı rotayı Unreal'da yürür.", rx.vstack(
        rx.hstack(busy_btn("Testi başlat", S.playtest, "playtest", size="3", disabled=(S.world_rev == 0) | (S.busy != "")),
                  rx.cond(S.busy == "playtest", rx.hstack(rx.text(S.phase, size="2"), rx.progress(value=S.progress, width="220px"), align="center")), spacing="4", align="center"),
        rx.cond(S.results.length() > 0, rx.hstack(
            rx.box(rx.table.root(rx.table.header(rx.table.row(*[rx.table.column_header_cell(h) for h in ("kontrolcü", "sonuç", "oyun süresi", "zemin sırası", "köprüden geçti")])),
                                 rx.table.body(rx.foreach(S.results, result_row)), variant="surface"),
                   rx.text("Köprü başarısı yalnız kara → köprü → karşı kara sırasıyla sayılır. Düşmek yolun imkânsız olduğunu kanıtlamaz.", size="1", color="var(--muted)", margin_top="8px"),
                   width="48%"),
            rx.box(figure(S.plot, "Kaydedilen hareket (kuşbakışı)"), flex="1"), spacing="4", align="start", width="100%")),
        rx.hstack(busy_btn("Karakterin gözünden video (~45 s, pencere açılır)", S.record_video, "video", variant="soft", size="3",
                           disabled=(S.world_rev == 0) | (S.busy != "")), spacing="4", align="center"),
        rx.cond(S.video != "", rx.vstack(
            rx.video(src=rx.get_upload_url(S.video), controls=True, muted=True, loop=True, playing=True, width="100%", height="auto",
                     class_name="figure"),
            rx.text("Gerçek Unreal, takip kamerası — ", S.video_note, size="1", color="var(--muted)"), spacing="1", width="100%")),
        spacing="4", width="100%"), enabled=S.world_rev > 0)


def revision_step():
    return step(5, "Çizerek geliştir", "Kâğıtta değiştir, yeniden yükle: yalnız değişen nesneler güncellenir, elle düzenlemelerin korunur.", rx.vstack(
        rx.hstack(
            rx.upload(rx.text("İkinci çizimi bırak", size="2"), id="rev", accept={"image/*": [".png", ".jpg", ".jpeg", ".webp"]}, max_files=1,
                      border="2px dashed #c9bfa9", border_radius="10px", padding="12px 18px", background="#fbf8f1"),
            rx.button("Karşılaştır", on_click=S.upload_rev(rx.upload_files(upload_id="rev")), variant="soft", disabled=S.busy != ""),
            rx.button("Örnek: Kroki 2-B", on_click=S.plan(str(P.EXAMPLES["Kroki 2-B (nehir genişletildi)"])), variant="outline", disabled=S.busy != ""),
            rx.cond(S.busy == "revision", rx.spinner()), spacing="3", align="center", wrap="wrap"),
        rx.cond(S.rev_ops.length() > 0, rx.hstack(
            rx.box(figure(S.rev_overlay, "İkinci çizimin yorumu"), width="40%"),
            rx.vstack(rx.text("Bulunan değişiklikler", weight="bold"), rx.foreach(S.rev_ops, lambda o: rx.text("• ", o, size="2")),
                      rx.button("Yamayı uygula", on_click=S.apply_rev, size="2"),
                      rx.box(class_name="stitch", width="100%"),
                      rx.text("Test düşerse:", size="2", weight="bold"),
                      rx.hstack(rx.button("Düzeltme öner", on_click=S.suggest_fix, variant="soft", size="2"),
                                rx.button("Öneriyi uygula", on_click=S.apply_fix, variant="outline", size="2", disabled=S.fix_text == "")),
                      rx.cond(S.fix_text != "", rx.text(S.fix_text, size="2")),
                      rx.text("Sonra 4. adımda testi yeniden çalıştır.", size="1", color="var(--muted)"), spacing="2", align="start"),
            spacing="5", align="start", width="100%")), spacing="4", width="100%"), enabled=S.world_rev > 0)


def notebook():
    return rx.box(
        rx.hstack(bolt(), rx.text("Laboratuvar defteri", class_name="serif", size="4", weight="bold"), spacing="2", align="center"),
        rx.text("Her adım gerçek çıktısıyla kaydedilir.", size="1", color="var(--muted)", margin_bottom="8px"),
        rx.box(class_name="stitch"),
        rx.cond(S.log.length() == 0, rx.text("Henüz bir şey yok. Bir çizimle başla.", size="2", color="var(--muted)", margin_top="10px")),
        rx.foreach(S.log, lambda x: rx.box(rx.hstack(rx.text(x["time"], class_name="logtime"), rx.badge(x["kind"], variant="soft", size="1"), spacing="2"),
                                           rx.text(x["text"], size="2"), class_name="logline")),
        class_name="card", position="sticky", top="16px", max_height="calc(100vh - 32px)", overflow_y="auto")


def zoom_dialog():
    return rx.dialog.root(rx.dialog.content(rx.image(src=rx.get_upload_url(S.zoom), width="100%"), rx.dialog.close(rx.button("Kapat", variant="soft", margin_top="10px")),
                                            max_width="96vw", width="96vw", on_pointer_down_outside=S.close_zoom),
                          open=S.zoom != "", on_open_change=lambda _: S.close_zoom())


def index():
    return rx.box(
        header(),
        rx.cond(S.error != "", rx.callout(S.error, icon="triangle_alert", color_scheme="red", margin="16px 28px 0")),
        rx.hstack(
            rx.vstack(drawing_step(), interpret_step(), world_step(), test_step(), revision_step(), spacing="5", flex="1", min_width="0"),
            rx.box(notebook(), width="340px", flex="none"),
            spacing="5", align="start", padding="22px 28px", width="100%"),
        zoom_dialog(), min_height="100vh")


app = rx.App(theme=rx.theme(appearance="light", accent_color="grass", gray_color="sand", radius="large"), stylesheets=["/studio.css"])
app.add_page(index, title="Sketch World Studio")
