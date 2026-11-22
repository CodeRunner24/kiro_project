// R-27/R-29 recorded demo: renders data.json (built by demo/build_demo.py from git-tracked recorded artifacts) in the
// R-29 "monster lab" design: four bulbs over the nine recorded steps, the monster whose parts are the technologies,
// one step at a time with the monster's bubble, one big media, the crossing meter and a closed "Lab notes" expander
// that holds every run ID, recorded date, JSON pointer and fact chip.
// Vanilla JS, no network beyond this site. All text from data.json is inserted with textContent.
(function () {
  "use strict";
  var data = null, current = 0, sel = 0;
  var PART = { cv: "eyes", sam: "brain", gemma: "brain", unreal: "heart", ppo: "legs", mcp: "arms" };
  var TAGS = ["hand", "eyes", "brain", "heart", "legs", "arms"];
  var HAND_TIP = "your drawing (code-drawn synthetic input in this demo)";

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = text;
    return e;
  }
  function link(href, text) {
    var a = el("a", null, text);
    a.href = href; a.target = "_blank"; a.rel = "noopener";
    return a;
  }
  function boltImg() {
    var b = el("img", "bolt");
    b.src = "lab/bolt.svg"; b.alt = "";
    return b;
  }
  // "Run ID" only for IDs read from the artifact; typed descriptions of files without a run ID are shown as "Source".
  function idLabel(item) { return item.id_kind === "run" ? "Run ID " : "Source "; }
  // A commit date is an upper bound (the commit that added the file), not a measured run date.
  function recordedText(r) {
    return r.kind === "commit" ? "recorded on or before " + r.date + " (commit " + r.commit + ")" : "recorded " + r.date;
  }
  function runIdLine(item) {
    var p = el("div", "meta");
    p.appendChild(document.createTextNode(idLabel(item)));
    p.appendChild(el("span", "runid", item.run_id));
    p.appendChild(document.createTextNode(" · " + recordedText(item.recorded) + " · "));
    var a = link(item.github, "raw file on GitHub");
    a.title = item.recorded.basis;
    p.appendChild(a);
    return p;
  }
  function stageOf(i) {
    var id = data.steps[i].id, found = 0;
    data.stages.forEach(function (st, k) { if (st.steps.indexOf(id) >= 0) found = k; });
    return found;
  }

  function header() {
    document.getElementById("recorded-banner").textContent = data.banner;
    document.getElementById("title").textContent = data.title;
    document.getElementById("subtitle").textContent = data.subtitle;
    document.getElementById("run-it").href = data.run_it_url;
    document.getElementById("run-it-primary").href = data.run_it_url;
    var tips = {};
    data.parts.forEach(function (p) {
      var k = PART[p.id];
      tips[k] = tips[k] ? tips[k] + "; " + p.label + ": " + p.tip : p.label + ": " + p.tip;
    });
    tips.hand = HAND_TIP;
    TAGS.forEach(function (k) { document.getElementById("part-" + k).title = tips[k] || ""; });
    var nav = document.getElementById("stages");
    data.stages.forEach(function (st, si) {
      var col = el("div", "stage");
      var bulb = el("div", "bulb todo");
      bulb.id = "bulb-" + st.id;
      bulb.appendChild(el("span", "glass", String(si + 1)));
      bulb.appendChild(el("span", "lbl", st.title));
      col.appendChild(bulb);
      var subs = el("div", "substeps");
      st.steps.forEach(function (sid) {
        var i = 0;
        data.steps.forEach(function (s, k) { if (s.id === sid) i = k; });
        var b = el("button", "stepitem", data.steps[i].title);
        b.type = "button"; b.id = "step-" + sid;
        b.addEventListener("click", function () { show(i); });
        subs.appendChild(b);
      });
      col.appendChild(subs);
      nav.appendChild(col);
    });
    document.getElementById("prev").addEventListener("click", function () { show(current - 1); });
    document.getElementById("next").addEventListener("click", function () { show(current + 1); });
    document.getElementById("lab-notes-toggle").addEventListener("click", function () {
      setNotes(this.getAttribute("aria-expanded") !== "true");
    });
    var zoom = document.getElementById("zoom");
    zoom.addEventListener("click", function () { zoom.hidden = true; });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") zoom.hidden = true;
      else if (zoom.hidden && e.key === "ArrowRight") show(current + 1);
      else if (zoom.hidden && e.key === "ArrowLeft") show(current - 1);
    });
  }

  function setNotes(open) {
    document.getElementById("lab-notes-toggle").setAttribute("aria-expanded", open ? "true" : "false");
    document.getElementById("lab-notes-body").hidden = !open;
  }

  function figure(a, f) {
    var isComparison = Boolean(f);
    f = f || document.getElementById("media");
    f.textContent = "";
    f.setAttribute("data-kind", a.kind);
    var frame = el("div", "media-frame");
    if (a.kind === "image") {
      var img = el("img");
      img.src = a.url; img.alt = a.label; img.loading = "eager";
      function zoomImage() {
        var z = document.getElementById("zoom");
        z.querySelector("img").src = a.url;
        z.querySelector(".zoomcap").textContent = a.label + " · " + idLabel(a) + a.run_id;
        z.hidden = false;
      }
      if (isComparison) {
        var enlarge = el("button", "compare-enlarge");
        enlarge.type = "button";
        enlarge.setAttribute("aria-label", "Enlarge: " + a.label);
        enlarge.addEventListener("click", zoomImage);
        enlarge.appendChild(img);
        frame.appendChild(enlarge);
      } else {
        img.addEventListener("click", zoomImage);
        frame.appendChild(img);
      }
    } else if (a.kind === "video") {
      var v = el("video");
      v.controls = true; v.preload = "metadata"; v.playsInline = true;
      if (a.poster) v.poster = a.poster;
      var src = el("source"); src.src = a.url; src.type = "video/mp4";
      v.appendChild(src);
      frame.appendChild(v);
      if (!v.canPlayType('video/mp4; codecs="avc1.42E01E"')) {
        var n = el("div", "codecnote");
        n.appendChild(document.createTextNode("This browser reports no H.264 support, so the poster (contact sheet) is shown. "));
        n.appendChild(link(a.url, "Download the mp4"));
        frame.appendChild(n);
      }
    } else {
      var box = el("div", "jsonbox");
      box.appendChild(document.createTextNode("Recorded file " + a.path.split("/").pop() + " (" + Math.round(a.bytes / 1024) + " KB). "));
      box.appendChild(link(a.url, "Open the copy here"));
      frame.appendChild(box);
    }
    f.appendChild(frame);
    var cap = el("figcaption");
    cap.appendChild(el("div", "caplabel", a.label));
    cap.appendChild(runIdLine(a));
    f.appendChild(cap);
  }

  function thumbs(st) {
    var box = document.getElementById("thumbs");
    box.textContent = "";
    box.hidden = st.artifacts.length < 2;
    if (box.hidden) return;
    st.artifacts.forEach(function (a, k) {
      var b = el("button", "thumb" + (k === sel ? " sel" : ""));
      b.type = "button"; b.setAttribute("data-art-index", String(k));
      b.title = a.label; b.setAttribute("aria-label", a.label);
      if (a.kind === "image" || (a.kind === "video" && a.poster)) {
        var img = el("img");
        img.src = a.kind === "image" ? a.url : a.poster; img.alt = a.kind === "image" ? a.label : "";
        b.appendChild(img);
        if (a.kind === "video") b.appendChild(el("span", "play", "▶"));
      } else {
        b.appendChild(el("span", "jsonname", a.path.split("/").pop()));
      }
      b.addEventListener("click", function () { sel = k; figure(st.artifacts[k]); thumbs(st); });
      box.appendChild(b);
    });
  }

  function chip(fact) {
    var c = el("div", "result");
    c.appendChild(el("div", "rlabel", fact.label));
    c.appendChild(el("div", "rvalue", fact.value));
    var m = el("div", "rmeta");
    m.appendChild(document.createTextNode(idLabel(fact)));
    m.appendChild(el("span", "runid", fact.run_id));
    m.appendChild(document.createTextNode(" · " + recordedText(fact.recorded) + " · "));
    var a = link(fact.github, fact.file.split("/").pop() + " " + fact.pointer);
    a.title = "Raw file on GitHub: " + fact.file + " (JSON pointer " + fact.pointer + ")";
    m.appendChild(a);
    c.appendChild(m);
    return c;
  }

  function mood(st) {
    if (current === 0) return "asleep";
    if (!st.gauge) return "awake";
    var lines = st.gauge.lines;
    return lines.every(function (l) { return l.k === l.n; }) ? "happy" : "worried";
  }

  function monster(st, m) {
    var state = { hand: current === 0 ? "now" : "on", eyes: "off", brain: "off", heart: "off", legs: "off", arms: "off" };
    if (current > 0) {
      for (var k = 0; k < current; k++) data.steps[k].parts.forEach(function (p) { state[PART[p]] = "on"; });
      st.parts.forEach(function (p) { state[PART[p]] = m === "happy" ? "on" : "now"; });
      if (m === "worried" && st.gauge.lines[0].k < st.gauge.lines[0].n) state.legs = "fail";
    }
    document.getElementById("monster").className = "monster-wrap mood-" + m + " " +
      TAGS.map(function (t) { return t + "-" + state[t]; }).join(" ");
    TAGS.forEach(function (t) { document.getElementById("part-" + t).className = "ptag " + state[t]; });
  }

  function bubble(st, m) {
    var b = document.getElementById("bubble");
    b.textContent = "";
    b.className = "bubble" + (m === "worried" ? " fail" : m === "happy" ? " ok" : "");
    if (m === "happy") b.appendChild(boltImg());
    b.appendChild(el("span", "lead" + (m === "happy" ? " alive" : ""), st.bubble.lead));
    b.appendChild(document.createTextNode(" " + st.bubble.text));
  }

  function card(st, i) {
    var c = document.getElementById("card");
    c.textContent = "";
    c.appendChild(el("h2", "cardtitle", "Step " + (i + 1) + " · " + st.title));
    if (st.gauge) {
      var lines = st.gauge.lines, l0 = lines[0];
      var g = el("div", "gauge" + (lines.every(function (l) { return l.k === l.n; }) ? " ok" : ""));
      g.id = "gauge";
      g.setAttribute("data-k", String(l0.k)); g.setAttribute("data-n", String(l0.n));
      g.style.setProperty("--frac", String(l0.k / l0.n));
      g.appendChild(el("div", "gtitle", "Crossing meter"));
      var dial = el("div", "dialbox"), img = el("img", "dial");
      img.src = "lab/gauge_dial.svg"; img.alt = "";
      dial.appendChild(img); dial.appendChild(el("div", "needle"));
      g.appendChild(dial);
      g.appendChild(el("div", "gnum", l0.k + " of " + l0.n));
      g.appendChild(el("div", "gcap", l0.label + " · " + idLabel(l0) + l0.run_id));
      c.appendChild(g);
      var kn = el("div", "kn");
      kn.id = "kn";
      lines.forEach(function (l) {
        var num = el("span", "num " + (l.k === l.n ? "success" : "fall"), l.k + "/" + l.n);
        num.title = idLabel(l) + l.run_id;
        kn.appendChild(num);
        var lab = el("span", null, l.label);
        lab.title = idLabel(l) + l.run_id + " · " + recordedText(l.recorded);
        kn.appendChild(lab);
      });
      c.appendChild(kn);
    }
    c.appendChild(el("p", "steptext", st.text));
    if (st.id === "fix") {
      st.notes.forEach(function (n) {
        if (n.indexOf("The drawing_rev_b bridge (revision 3) was lengthened by the scripted loop") === 0) c.appendChild(el("p", "honest", n));
      });
    }
  }

  function action(i) {
    var last = i === data.steps.length - 1;
    document.getElementById("prev").hidden = i === 0;
    var next = document.getElementById("next");
    next.hidden = last;
    next.textContent = "";
    if (!last) {
      next.appendChild(boltImg());
      next.appendChild(document.createTextNode("Next: " + data.steps[i + 1].title + " →"));
    }
    document.getElementById("run-it-primary").hidden = !last;
    document.getElementById("counter").textContent = "Step " + (i + 1) + " of " + data.steps.length;
  }

  function notes(st) {
    var body = document.getElementById("lab-notes-body");
    body.textContent = "";
    var n = st.facts.length;
    document.getElementById("lab-notes-summary").textContent =
      "Lab notes: run IDs, recorded dates, files and all " + n + " recorded results";
    if (st.notes.length) {
      var ul = el("ul", "notes");
      st.notes.forEach(function (t) { ul.appendChild(el("li", null, t)); });
      body.appendChild(ul);
    }
    body.appendChild(el("h3", null, "Recorded results"));
    var res = el("div", "results");
    st.facts.forEach(function (f) { res.appendChild(chip(f)); });
    body.appendChild(res);
    if (st.gauge) {
      body.appendChild(el("h3", null, "Crossing meter: where k and N come from"));
      var gl = el("ul", "sources");
      st.gauge.lines.forEach(function (l) {
        var li = el("li");
        li.appendChild(el("b", null, l.k + "/" + l.n + " " + l.label + " (controller " + l.controller + ")"));
        li.appendChild(runIdLine(l));
        gl.appendChild(li);
      });
      body.appendChild(gl);
    }
    body.appendChild(el("h3", null, "Recorded files"));
    var fl = el("ul", "sources");
    st.artifacts.forEach(function (a) {
      var li = el("li");
      li.appendChild(el("b", null, a.label));
      li.appendChild(runIdLine(a));
      if (a.kind === "json") li.appendChild(link(a.url, "Open " + a.path.split("/").pop() + " (copy in this site)"));
      fl.appendChild(li);
    });
    body.appendChild(fl);
    if (st.bubble.values.length) {
      body.appendChild(el("h3", null, "Values in the speech bubble"));
      var bl = el("ul", "sources");
      st.bubble.values.forEach(function (v) {
        var li = el("li");
        li.appendChild(document.createTextNode(v.name + " = " + v.value + " · "));
        var a = link(v.github, v.file + "#" + v.pointer);
        a.title = "Raw file on GitHub (JSON pointer " + v.pointer + ")";
        li.appendChild(a);
        bl.appendChild(li);
      });
      body.appendChild(bl);
    }
    body.appendChild(el("p", "foot", "Built from commit " + data.generated_from_commit.slice(0, 7) +
      " by demo/build_demo.py. Every value is read from a recorded artifact by a JSON pointer; " + data.controller_note)).id = "foot";
  }

  function show(i) {
    if (i < 0 || i >= data.steps.length) return;
    current = i; sel = 0;
    var st = data.steps[i], si = stageOf(i);
    data.steps.forEach(function (s, k) {
      var b = document.getElementById("step-" + s.id);
      b.className = "stepitem" + (k === i ? " current" : k < i ? " done" : "");
      b.setAttribute("aria-current", k === i ? "step" : "false");
    });
    data.stages.forEach(function (s, k) {
      var b = document.getElementById("bulb-" + s.id);
      b.className = "bulb " + (k < si ? "done" : k === si ? "now" : "todo");
      b.querySelector(".glass").textContent = k < si ? "✓" : String(k + 1);
    });
    var m = mood(st);
    monster(st, m);
    var panel = document.getElementById("panel");
    panel.setAttribute("data-step", st.id);
    bubble(st, m);
    if (st.id === "codex-mcp") {
      var comparison = document.getElementById("media");
      comparison.textContent = "";
      comparison.setAttribute("data-kind", "compare");
      st.artifacts.forEach(function (a) {
        var item = el("figure", "fig");
        figure(a, item);
        comparison.appendChild(item);
      });
      var thumbsBox = document.getElementById("thumbs");
      thumbsBox.textContent = "";
      thumbsBox.hidden = true;
    } else {
      figure(st.artifacts[0]);
      thumbs(st);
    }
    card(st, i);
    action(i);
    notes(st);
    setNotes(false);
    // R-32: one lightning flash when the world step (the world is generated) is shown; CSS in lab.css (.zap)
    var oldZap = document.getElementById("zap");
    if (oldZap) oldZap.remove();
    if (st.id === "world") {
      var z = el("div", "zap"); z.id = "zap"; z.setAttribute("aria-hidden", "true");
      document.body.appendChild(z);
    }
    if (location.hash !== "#" + st.id) history.replaceState(null, "", "#" + st.id);
    window.scrollTo(0, 0);
  }

  fetch("data.json", { cache: "no-cache" }).then(function (r) {
    if (!r.ok) throw new Error("data.json HTTP " + r.status);
    return r.json();
  }).then(function (d) {
    data = d;
    header();
    var start = 0, h = location.hash.slice(1);
    data.steps.forEach(function (s, k) { if (s.id === h) start = k; });
    show(start);
    document.body.setAttribute("data-ready", "1");
  }).catch(function (e) {
    document.getElementById("recorded-banner").textContent = "Recorded demo: could not load data.json (" + e.message + "). Serve the folder over HTTP.";
  });
})();
