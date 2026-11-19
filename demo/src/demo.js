// R-27 recorded demo: renders data.json (built by demo/build_demo.py from git-tracked recorded artifacts).
// Vanilla JS, no network beyond this site. All text from data.json is inserted with textContent.
(function () {
  "use strict";
  var data = null, current = 0;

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

  function header() {
    document.getElementById("recorded-banner").textContent = data.banner;
    document.getElementById("title").textContent = data.title;
    document.getElementById("subtitle").textContent = data.subtitle;
    document.getElementById("run-it").href = data.run_it_url;
    var parts = document.getElementById("parts");
    data.parts.forEach(function (p, i) {
      if (i) parts.appendChild(el("span", "seam"));
      var s = el("span", "part");
      s.id = "part-" + p.id; s.title = p.tip;
      s.appendChild(el("span", "lamp"));
      s.appendChild(document.createTextNode(p.label));
      parts.appendChild(s);
    });
    var nav = document.getElementById("stepper");
    data.steps.forEach(function (st, i) {
      if (i) nav.appendChild(el("span", "stepline"));
      var b = el("button", "stepitem");
      b.type = "button"; b.id = "step-" + st.id;
      b.appendChild(el("span", "stepdot", String(i + 1)));
      b.appendChild(document.createTextNode(st.title));
      b.addEventListener("click", function () { show(i); });
      nav.appendChild(b);
    });
    document.getElementById("prev").addEventListener("click", function () { show(current - 1); });
    document.getElementById("next").addEventListener("click", function () { show(current + 1); });
    document.getElementById("foot").textContent = "Built from commit " + data.generated_from_commit.slice(0, 7) +
      " by demo/build_demo.py. Every value is read from a recorded artifact by a JSON pointer; " + data.controller_note;
    var zoom = document.getElementById("zoom");
    zoom.addEventListener("click", function () { zoom.hidden = true; });
    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") zoom.hidden = true;
      else if (zoom.hidden && e.key === "ArrowRight") show(current + 1);
      else if (zoom.hidden && e.key === "ArrowLeft") show(current - 1);
    });
  }

  function figure(a) {
    var f = el("figure", "fig");
    f.setAttribute("data-kind", a.kind);
    if (a.kind === "image") {
      var img = el("img");
      img.src = a.url; img.alt = a.label; img.loading = "eager";
      img.addEventListener("click", function () {
        var z = document.getElementById("zoom");
        z.querySelector("img").src = a.url;
        z.querySelector(".zoomcap").textContent = a.label + " · " + idLabel(a) + a.run_id;
        z.hidden = false;
      });
      f.appendChild(img);
    } else if (a.kind === "video") {
      var v = el("video");
      v.controls = true; v.preload = "metadata"; v.playsInline = true;
      if (a.poster) v.poster = a.poster;
      var src = el("source"); src.src = a.url; src.type = "video/mp4";
      v.appendChild(src);
      f.appendChild(v);
      if (!v.canPlayType('video/mp4; codecs="avc1.42E01E"')) {
        var n = el("div", "codecnote");
        n.appendChild(document.createTextNode("This browser reports no H.264 support, so the poster (contact sheet) is shown. "));
        n.appendChild(link(a.url, "Download the mp4"));
        f.appendChild(n);
      }
    } else {
      var box = el("div", "jsonbox");
      box.appendChild(document.createTextNode("Recorded file " + a.path.split("/").pop() + " (" + Math.round(a.bytes / 1024) + " KB). "));
      box.appendChild(link(a.url, "Open the copy here"));
      f.appendChild(box);
    }
    var cap = el("figcaption");
    cap.appendChild(el("div", null, a.label));
    cap.appendChild(runIdLine(a));
    f.appendChild(cap);
    return f;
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

  function show(i) {
    if (i < 0 || i >= data.steps.length) return;
    current = i;
    var st = data.steps[i];
    data.steps.forEach(function (s, k) {
      var b = document.getElementById("step-" + s.id);
      b.className = "stepitem" + (k === i ? " current" : k < i ? " done" : "");
      b.setAttribute("aria-current", k === i ? "step" : "false");
    });
    data.parts.forEach(function (p) {
      document.getElementById("part-" + p.id).className = "part" + (st.parts.indexOf(p.id) >= 0 ? " done" : "");
    });
    var panel = document.getElementById("panel");
    panel.textContent = "";
    panel.setAttribute("data-step", st.id);
    panel.appendChild(el("h2", "title serif", (i + 1) + ". " + st.title));
    panel.appendChild(el("p", "steptext", st.text));
    if (st.notes.length) {
      var ul = el("ul", "notes");
      st.notes.forEach(function (n) { ul.appendChild(el("li", null, n)); });
      panel.appendChild(ul);
    }
    panel.appendChild(el("div", "stitch"));
    var cols = el("div", "cols"), figs = el("div", "figs"), res = el("div", "results");
    st.artifacts.forEach(function (a) { figs.appendChild(figure(a)); });
    res.appendChild(el("h3", null, "Recorded results"));
    st.facts.forEach(function (f) { res.appendChild(chip(f)); });
    cols.appendChild(figs); cols.appendChild(res);
    panel.appendChild(cols);
    document.getElementById("prev").disabled = i === 0;
    document.getElementById("next").disabled = i === data.steps.length - 1;
    document.getElementById("counter").textContent = "Step " + (i + 1) + " of " + data.steps.length;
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
