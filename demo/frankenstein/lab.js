const $ = (id) => document.getElementById(id);
const recordedStage = $("recorded-stage");
const stageButtons = [...document.querySelectorAll("[data-stage]")];
const frame = $("studio-frame");
const playFilm = $("play-film");
const filmDialog = $("film-dialog");
const openStudio = $("open-studio");
const shareWorld = $("share-world");
const titles = {drawing: "Sketch", overlay: "Studio map", unreal: "Unreal world"};
let selected;
let stage = "drawing";
let live;

function renderStage() {
    const image = $("world-image");
    image.src = selected[stage];
    image.alt = `${selected.title} · ${titles[stage]}`;
    $("world-caption").textContent = stage === "drawing"
        ? selected.source : stage === "overlay"
            ? "Objects and a route extracted from the same sketch."
            : "A recorded Unreal view of the same scene.";
    stageButtons.forEach((button) => button.setAttribute("aria-pressed", button.dataset.stage === stage));
    const url = new URL(location.href);
    url.searchParams.set("world", selected.id);
    url.searchParams.set("view", stage);
    history.replaceState(null, "", url);
}

function closeStudio() {
    frame.removeAttribute("src");
    $("studio-area").hidden = true;
    recordedStage.hidden = false;
}

function chooseWorld(world, view = "drawing") {
    selected = world;
    stage = view;
    $("world-title").textContent = world.title;
    $("world-note").textContent = world.note;
    document.querySelectorAll("[data-world]").forEach((item) => {
        item.setAttribute("aria-pressed", item.dataset.world === world.id);
    });
    closeStudio();
    renderStage();
}

function worldButton(world) {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "world";
    card.dataset.world = world.id;
    const thumb = document.createElement("img");
    thumb.src = world.thumb;
    thumb.alt = "";
    const label = document.createElement("span");
    label.textContent = world.title;
    card.append(thumb, label);
    card.addEventListener("click", () => chooseWorld(world));
    return card;
}

function showProof(step) {
    $("proof-note").textContent = step.note;
    document.querySelectorAll("[data-proof]").forEach((button) => {
        button.setAttribute("aria-pressed", button.dataset.proof === String(step.revision));
    });
    $("proof-results").replaceChildren(...step.cases.map((test) => {
        const block = document.createElement("div");
        block.className = "proof-line";
        const title = document.createElement("strong");
        title.textContent = test.name;
        const scores = document.createElement("span");
        scores.className = test.passed ? "scores" : "scores fail";
        scores.textContent = test.scores.map(({label, score}) => `${label} ${score}`).join(" · ");
        block.append(title, scores);
        return block;
    }));
    $("proof-image").src = step.image;
    $("proof-image").alt = `Village Market · ${step.title} · map and recorded controller trace`;
    $("proof-json").href = step.result;
}

async function readJSON(path, options) {
    const response = await fetch(path, options);
    if (!response.ok) throw new Error(`${path} · HTTP ${response.status}`);
    return response.json();
}

async function studioStatus() {
    try {
        live = await readJSON("local-studio.json", {cache: "no-store"});
    } catch {
        live = null;
    }
    openStudio.hidden = !live?.url;
}

openStudio.addEventListener("click", async () => {
    await studioStatus();
    if (!live?.url || !live.ready) {
        $("world-note").textContent = "Studio is starting. Try again when it is ready.";
        return;
    }
    const url = new URL(live.url);
    url.searchParams.set("preset", selected.id);
    url.searchParams.set("session", crypto.randomUUID());
    frame.src = url.href;
    recordedStage.hidden = true;
    $("studio-area").hidden = false;
});

shareWorld.addEventListener("click", async () => {
    const url = new URL(location.href);
    url.hash = "worlds";
    try {
        await navigator.clipboard.writeText(url.href);
        shareWorld.textContent = "Link copied";
    } catch {
        shareWorld.textContent = "Copy from the address bar";
    }
    setTimeout(() => { shareWorld.textContent = "Copy world link"; }, 2500);
});

$("close-studio").addEventListener("click", closeStudio);
stageButtons.forEach((button) => button.addEventListener("click", () => {
    closeStudio();
    stage = button.dataset.stage;
    renderStage();
}));
playFilm.addEventListener("click", () => {
    filmDialog.showModal();
    $("film").play().catch(() => {});
});
filmDialog.addEventListener("close", () => $("film").pause());

async function load() {
    const data = await readJSON("worlds.json");
    $("world-list").replaceChildren(...data.worlds.map(worldButton));
    const search = new URLSearchParams(location.search);
    const world = data.worlds.find((item) => item.id === search.get("world")) ?? data.worlds[0];
    const view = search.get("view");
    chooseWorld(world, Object.hasOwn(titles, view) ? view : "drawing");
    shareWorld.hidden = false;
    if (data.proof.length) {
        $("proof-stages").replaceChildren(...data.proof.map((step) => {
            const button = document.createElement("button");
            button.type = "button";
            button.dataset.proof = step.revision;
            button.textContent = step.title;
            button.addEventListener("click", () => showProof(step));
            return button;
        }));
        showProof(data.proof[0]);
    } else {
        $("playtests").hidden = true;
    }
    await studioStatus();
}

load().catch((error) => {
    $("world-note").textContent = "The demo could not load. Reload the page to try again.";
    console.error(error);
});
