// Sketch World site. All content comes from site.json, which demo/build_site.py writes from recorded artifacts.
const $ = (id) => document.getElementById(id);
const el = (tag, props = {}, ...children) => {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
};
const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
let data;

async function readJSON(path) {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path} · HTTP ${response.status}`);
  return response.json();
}

// A lost picture should not leave a hole: the monster owns up to it.
function guardImage(img) {
  img.addEventListener("error", () => {
    img.alt = "The monster ate this picture. Reload the page to get it back.";
    img.classList.add("eaten");
  }, {once: true});
  return img;
}

/* ---------- lightning ---------- */
function zap() {
  if (reduceMotion) return;
  const flash = el("div", {className: "zap"});
  document.body.append(flash);
  setTimeout(() => flash.remove(), 1200);
}

/* ---------- film ---------- */
function filmNode(autoplay) {
  const film = data.film;
  if (film.youtube_id) {
    return el("iframe", {
      src: `https://www.youtube-nocookie.com/embed/${film.youtube_id}?rel=0${autoplay ? "&autoplay=1" : ""}`,
      title: "Sketch World film", allow: "autoplay; encrypted-media; picture-in-picture; fullscreen", allowFullscreen: true,
    });
  }
  const video = el("video", {src: film.src, controls: true, playsInline: true, poster: film.poster, preload: "metadata"});
  if (autoplay) video.autoplay = true;
  return video;
}

function openFilm() {
  zap();
  $("hero-video").pause();
  $("dialog-film").replaceChildren(filmNode(true));
  $("film-dialog").showModal();
}

function setupHero() {
  const hero = $("hero-video");
  hero.src = data.film.teaser || data.film.src;
  hero.poster = data.film.poster;
  if (!reduceMotion) hero.play().catch(() => {});
  $("hero-play").addEventListener("click", openFilm);
  $("play-film").addEventListener("click", openFilm);
  $("film-dialog").addEventListener("close", () => {
    $("dialog-film").replaceChildren();
    if (!reduceMotion) hero.play().catch(() => {});
  });
  $("facts").replaceChildren(...data.facts.map((f) => el("li", {}, el("b", {textContent: f.value}), el("span", {textContent: f.label}))));
}

/* ---------- the creature ---------- */
async function setupCreature() {
  const holder = $("monster");
  try {
    const svg = await (await fetch("lab/monster.svg")).text();
    holder.innerHTML = svg;
  } catch {
    holder.textContent = "";
  }
  const buttons = data.parts.map((part) => {
    const button = el("button", {type: "button", className: "part-btn", role: "listitem"},
      el("i"), el("div", {}, el("b", {textContent: part.name}), el("span", {textContent: part.tech})));
    button.dataset.part = part.id;
    button.addEventListener("click", () => choosePart(part));
    return button;
  });
  $("parts").replaceChildren(...buttons);
  holder.addEventListener("click", (event) => {
    const hit = event.target.closest(".part");
    if (!hit) return;
    const part = data.parts.find((p) => p.svg && hit.classList.contains(p.svg));
    if (part) choosePart(part);
  });
  choosePart(data.parts[0], false);
}

const visited = new Set();
function choosePart(part, user = true) {
  const holder = $("monster");
  visited.add(part.id);
  for (const p of data.parts) {
    if (!p.svg) continue;
    holder.classList.toggle(`${p.svg}-now`, p.id === part.id);
    holder.classList.toggle(`${p.svg}-on`, visited.has(p.id) && p.id !== part.id);
    holder.classList.toggle(`${p.svg}-off`, !visited.has(p.id));
  }
  document.querySelectorAll(".part-btn").forEach((b) => {
    b.setAttribute("aria-pressed", b.dataset.part === part.id);
    b.classList.toggle("lit", visited.has(b.dataset.part));
  });
  const alive = visited.size === data.parts.length;
  holder.classList.toggle("mood-asleep", visited.size < 3);
  holder.classList.toggle("mood-awake", visited.size >= 3 && !alive);
  holder.classList.toggle("mood-happy", alive);
  $("part-card").replaceChildren(
    el("p", {className: "muted", textContent: `${visited.size} of ${data.parts.length} parts awake`}),
    el("h3", {textContent: part.name}),
    el("p", {className: "tech", textContent: part.tech}),
    el("p", {textContent: part.what}),
    part.files?.length ? el("p", {className: "files"}, "In the repo: ", ...part.files.flatMap((f, i) => [i ? ", " : "", el("code", {textContent: f})])) : null,
  );
  if (alive && user) {
    zap();
    say("IT'S ALIVE! All seven parts are humming.");
  } else if (user) {
    say(part.quip);
  }
}

/* ---------- worlds ---------- */
let world;
let view = "drawing";

function setupWorlds() {
  const tabs = data.worlds.map((w) => {
    const tab = el("button", {type: "button", className: "world-tab", role: "tab"},
      guardImage(el("img", {src: w.thumb, alt: ""})), el("span", {textContent: w.title}));
    tab.dataset.world = w.id;
    tab.addEventListener("click", () => chooseWorld(w, "drawing"));
    return tab;
  });
  $("world-tabs").replaceChildren(...tabs);
  document.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
    view = b.dataset.view;
    renderWorld();
  }));
  guardImage($("world-image"));
  const params = new URLSearchParams(location.search);
  const start = data.worlds.find((w) => w.id === params.get("world")) ?? data.worlds[0];
  chooseWorld(start, params.get("view") || "drawing", false);
}

function chooseWorld(w, v, user = true) {
  world = w;
  view = v;
  document.querySelectorAll(".world-tab").forEach((t) => t.setAttribute("aria-selected", t.dataset.world === w.id));
  $("world-title").textContent = w.title;
  $("world-note").textContent = w.note;
  $("world-source").textContent = w.source;
  $("tour-button").hidden = !w.tour;
  $("landmarks").replaceChildren(...w.landmarks.map((m, i) => {
    const button = el("button", {type: "button", className: "landmark"},
      guardImage(el("img", {src: m.drawing, alt: `Drawn ${m.label}`, loading: "lazy"})),
      guardImage(el("img", {src: m.unreal, alt: `${m.label} in Unreal`, loading: "lazy"})),
      el("span", {textContent: m.label}));
    button.dataset.index = i;
    button.addEventListener("click", () => { view = `landmark:${i}`; renderWorld(); });
    return el("li", {}, button);
  }));
  renderWorld();
  if (user) say(w.quip);
}

function renderWorld() {
  const img = $("world-image");
  const video = $("world-video");
  const isTour = view === "tour" && world.tour;
  const landmark = view.startsWith("landmark:") ? world.landmarks[Number(view.split(":")[1])] : null;
  document.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.view === view));
  document.querySelectorAll(".landmark").forEach((b) => b.setAttribute("aria-pressed", landmark && Number(b.dataset.index) === world.landmarks.indexOf(landmark)));
  img.hidden = isTour;
  video.hidden = !isTour;
  if (isTour) {
    if (video.getAttribute("src") !== world.tour) video.src = world.tour;
    video.play().catch(() => {});
    $("world-caption").textContent = "A recorded Unreal camera tour: the frozen PPO tester walks the drawn route while the camera visits each landmark.";
  } else {
    video.pause();
    const src = landmark ? landmark.unreal : world[view === "tour" ? "unreal" : view];
    img.src = src;
    img.alt = landmark ? `${landmark.label} built in Unreal` : `${world.title}: ${view}`;
    $("world-caption").textContent = landmark
      ? `${landmark.label}: rendered in Unreal from the player's height. The thumbnail on the left is the same spot on the sketch.`
      : {drawing: world.source, overlay: "What Studio read: objects, sizes in meters and the red route.", unreal: "The same scene built by the Unreal C++ world builder."}[view] ?? "";
  }
  const url = new URL(location.href);
  url.searchParams.set("world", world.id);
  url.searchParams.set("view", view.startsWith("landmark") ? "unreal" : view);
  history.replaceState(null, "", url);
}

/* ---------- break and fix ---------- */
function setupFix() {
  if (!data.proof?.length) {
    $("fix").hidden = true;
    return;
  }
  $("fix-steps").replaceChildren(...data.proof.map((step) => {
    const broken = step.cases.some((c) => !c.passed);
    const button = el("button", {type: "button", textContent: `${step.revision}. ${step.title}`, className: broken ? "broken" : ""});
    button.dataset.step = step.revision;
    button.addEventListener("click", () => showStep(step, true));
    return button;
  }));
  guardImage($("fix-image"));
  showStep(data.proof[0], false);
}

function showStep(step, user) {
  document.querySelectorAll("[data-step]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.step === String(step.revision)));
  $("fix-note").textContent = step.note;
  $("fix-results").replaceChildren(...step.cases.map((c) => el("div", {className: "proof-line"},
    el("strong", {textContent: c.name}),
    el("span", {className: c.passed ? "scores" : "scores fail", textContent: c.scores.map((s) => `${s.label} ${s.score}`).join(" · ")}))));
  $("fix-image").src = step.image;
  $("fix-image").alt = `Village Market, ${step.title}: map and recorded trace`;
  $("fix-json").href = step.result;
  if (!user) return;
  const broken = step.cases.some((c) => !c.passed);
  if (broken) say("Oh no. The delivery route skips the well. Five out of five, all wrong.");
  else if (step.revision > 1) { zap(); say("Fixed! Same five starts, same policies, all green again."); }
  else say("Version one: both routes pass. Now watch what a redraw does.");
}

/* ---------- lab tour ---------- */
function setupLab() {
  const frame = $("lab-iframe");
  $("lab-start").addEventListener("click", () => {
    frame.src = frame.dataset.src;
    $("lab-start").remove();
    say("Press the green button inside the lab to bring the drawing to life.");
  });
}

/* ---------- kiro ---------- */
function setupKiro() {
  const groups = data.kiro.groups.map((g) => el("article", {className: "kiro-card"},
    el("div", {className: "count", textContent: String(g.items.length)}),
    el("h3", {textContent: g.title}),
    el("p", {className: "muted", textContent: g.text}),
    el("ul", {}, ...g.items.map((item) => el("li", {}, el("button", {type: "button", textContent: item.name, onclick: () => showFile(item)})))),
  ));
  $("kiro-grid").replaceChildren(...groups);
  const first = data.kiro.groups.flatMap((g) => g.items).find((i) => i.path === data.kiro.featured) ?? data.kiro.groups[0].items[0];
  showFile(first, false);
}

function showFile(item, user = true) {
  $("kiro-file-name").textContent = item.path;
  $("kiro-file-note").textContent = item.note || "";
  $("kiro-file").firstElementChild.textContent = data.kiro.files[item.path] ?? "";
  if (user) {
    say("That file is real. Kiro read it every time it touched the code.");
    $("kiro-file").scrollTop = 0;
  }
}

/* ---------- get it ---------- */
function setupGet() {
  $("get-grid").replaceChildren(...data.get.map((g) => {
    const card = el(g.href ? "a" : "div", {className: "get-card"}, el("b", {textContent: g.title}), el("span", {textContent: g.text}),
      g.code ? el("code", {textContent: g.code}) : null);
    if (g.href) { card.href = g.href; card.rel = "noopener"; }
    return card;
  }));
}

/* ---------- the guide ---------- */
let sayTimer;
function say(text) {
  if (!text) return;
  const bubble = $("guide-bubble");
  bubble.classList.remove("hidden");
  bubble.textContent = text;
  clearTimeout(sayTimer);
  sayTimer = setTimeout(() => bubble.classList.add("hidden"), innerWidth < 640 ? 4500 : 9000);
}

function setupGuide() {
  const lines = data.guide;
  const seen = new Set();
  const observer = new IntersectionObserver((entries) => {
    for (const entry of entries) {
      if (!entry.isIntersecting) continue;
      const id = entry.target.id;
      document.querySelectorAll(".bar nav a").forEach((a) => a.classList.toggle("here", a.getAttribute("href") === `#${id}`));
      if (!seen.has(id) && lines[id]) {
        seen.add(id);
        say(lines[id]);
      }
    }
  }, {threshold: 0.35});
  document.querySelectorAll("main > section").forEach((s) => observer.observe(s));
  let pokes = 0;
  $("guide-head").addEventListener("click", () => {
    const pool = data.pokes;
    say(pool[pokes++ % pool.length]);
    if (pokes % pool.length === 0) zap();
  });
}

async function main() {
  data = await readJSON("site.json");
  setupHero();
  setupWorlds();
  setupFix();
  setupLab();
  setupKiro();
  setupGet();
  setupGuide();
  await setupCreature();
}

main().catch((error) => {
  console.error(error);
  say("Something in the lab blew a fuse. Reload the page and I'll try again.");
});
