/* Shared mockup behaviour: tile colors by quality, teach/learn switch, filters, drawer,
   carousel and the class list. Each mockup supplies its own tile and slide templates. */
(function () {
  var W = window.MOCK_WORKSHOPS, FEAT = window.MOCK_FEATURED, ART = window.MOCK_ART;
  function $(s, el) { return (el || document).querySelector(s); }
  function $$(s, el) { return Array.prototype.slice.call((el || document).querySelectorAll(s)); }
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }

  /* ---- color by quality: each quality is a hue family, each tile takes the next shade ---- */
  var FEELS = {
    "fun": { label: "Fun", hues: [350, 22, 44, 330, 8, 52, 30, 340], pop: "#FFE14D" },
    "playful + creative": { label: "Playful + creative", hues: [96, 150, 170, 80], pop: "#FFD23F" },
    "theoretical": { label: "Theoretical", hues: [266, 290, 250], pop: "#7CF2C9" },
    "serious": { label: "Serious", hues: [206, 222, 190, 238, 214], pop: "#FFB547" }
  };
  var seen = {};
  W.forEach(function (w) {
    var f = FEELS[w.feel], i = seen[w.feel] = (seen[w.feel] || 0) + 1, h = f.hues[(i - 1) % f.hues.length];
    var light = h > 40 && h < 70 ? 70 : 77;
    w.c = { h: h, bg: "hsl(" + h + " 92% " + light + "%)", soft: "hsl(" + h + " 90% 92%)", deep: "hsl(" + h + " 78% 40%)",
      pop: (h > 40 && h < 70) ? "#FF5FA2" : f.pop };
    w.feelLabel = f.label;
    w.style = "--bg:" + w.c.bg + ";--soft:" + w.c.soft + ";--deep:" + w.c.deep + ";--pop:" + w.c.pop;
    w.art = ART(w.slug);
    w.badges = [];
    if (w.quick) w.badges.push("5-minute");
    if (w.tags.indexOf("standalone") >= 0) w.badges.push("Standalone");
  });
  var bySlug = {}; W.forEach(function (w) { bySlug[w.slug] = w; });

  var M = window.Mock = { workshops: W, featured: FEAT.map(function (s) { return bySlug[s]; }), feels: FEELS, esc: esc };

  /* ---- teach / learn ---- */
  var mode = "teach";
  try { mode = localStorage.getItem("mock-mode") || "teach"; } catch (e) {}
  function setMode(m) {
    mode = m;
    document.documentElement.setAttribute("data-mode", m);
    $$("[data-mode-btn]").forEach(function (b) { b.setAttribute("aria-pressed", b.dataset.modeBtn === m ? "true" : "false"); });
    try { localStorage.setItem("mock-mode", m); } catch (e) {}
    apply();
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-mode-btn]");
    if (b) setMode(b.dataset.modeBtn);
    var t = ev.target.closest("[data-mode-toggle]");
    if (t) setMode(mode === "teach" ? "learn" : "teach");
  });

  /* ---- class list ---- */
  var bag = [];
  function syncBag() {
    $$("[data-bag-count]").forEach(function (el) { el.textContent = bag.length; el.hidden = !bag.length; });
    $$("[data-add]").forEach(function (b) {
      var on = bag.indexOf(b.dataset.add) >= 0;
      b.setAttribute("aria-pressed", on ? "true" : "false");
      var l = b.querySelector("[data-add-label]");
      if (l) l.textContent = on ? "In my class" : "Add to my class";
    });
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-add]");
    if (!b) return;
    ev.preventDefault();
    var i = bag.indexOf(b.dataset.add);
    if (i >= 0) bag.splice(i, 1); else bag.push(b.dataset.add);
    syncBag();
    $$("[data-bag]").forEach(function (el) { el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump"); });
  });

  /* ---- filters ---- */
  var GROUPS = {
    time: { label: "Time", opts: [["short", "Under 15 min"], ["mid", "15–30 min"], ["long", "Over 30 min"]],
      test: function (w, v) { return v === "short" ? w.minutes < 15 : v === "mid" ? w.minutes >= 15 && w.minutes <= 30 : w.minutes > 30; } },
    size: { label: "Group size", opts: [["any", "Any size"], ["pairs", "Pairs"], ["small", "Small groups"], ["whole", "Whole class"]],
      test: function (w, v) { return w.sizeKeys.indexOf(v) >= 0; } },
    topic: { label: "Topic", opts: [], test: function (w, v) { return w.seriesSlug === v; } },
    feel: { label: "Feel", opts: Object.keys(FEELS).map(function (k) { return [k, FEELS[k].label]; }),
      test: function (w, v) { return w.feel === v; } },
    solo: { label: "Solo or group", opts: [["1", "Works alone"], ["0", "Needs other people"]],
      test: function (w, v) { return (w.alone ? "1" : "0") === v; } },
    mat: { label: "Materials", opts: [["none", "Nothing"], ["paper", "Paper and pen"], ["bag", "Things from your bag"], ["device", "Phone or laptop"], ["screen", "Projector or screen"]],
      test: function (w, v) { return w.mats.indexOf(v) >= 0; } }
  };
  var seriesSeen = {};
  W.forEach(function (w) { if (!seriesSeen[w.seriesSlug]) { seriesSeen[w.seriesSlug] = 1; GROUPS.topic.opts.push([w.seriesSlug, w.series]); } });
  M.groups = GROUPS;
  var sel = {}; Object.keys(GROUPS).forEach(function (g) { sel[g] = []; });
  var sort = "featured";

  M.optionsHTML = function (g, cls) {
    return GROUPS[g].opts.map(function (o) {
      var n = W.filter(function (w) { return GROUPS[g].test(w, o[0]); }).length;
      return '<label class="' + (cls || "opt") + '"><input type="checkbox" data-f="' + g + '" value="' + o[0] + '"><span>' + esc(o[1]) + " <small>" + n + "</small></span></label>";
    }).join("");
  };

  function apply() {
    var grid = $("[data-grid]");
    if (!grid) return;
    var shown = 0;
    var tiles = $$("[data-tile]", grid);
    tiles.forEach(function (t) {
      var w = bySlug[t.dataset.tile];
      var ok = Object.keys(sel).every(function (g) {
        return !sel[g].length || sel[g].some(function (v) { return GROUPS[g].test(w, v); });
      });
      t.hidden = !ok; if (ok) shown++;
    });
    tiles.sort(function (a, b) {
      var wa = bySlug[a.dataset.tile], wb = bySlug[b.dataset.tile];
      if (mode === "learn" && wa.alone !== wb.alone) return wa.alone ? -1 : 1;
      if (sort === "short") return wa.minutes - wb.minutes;
      return W.indexOf(wa) - W.indexOf(wb);
    }).forEach(function (t) { grid.appendChild(t); });
    $$("[data-count]").forEach(function (el) { el.textContent = shown; });
    $$("[data-empty]").forEach(function (el) { el.hidden = shown > 0; });
    // active chips + dropdown badges
    var chips = [];
    Object.keys(sel).forEach(function (g) {
      sel[g].forEach(function (v) {
        var o = GROUPS[g].opts.filter(function (x) { return x[0] === v; })[0];
        chips.push('<button type="button" class="active-chip" data-unset="' + g + ":" + v + '">' + esc(o[1]) + ' <span aria-hidden="true">×</span><span class="sr">Remove filter</span></button>');
      });
      $$('[data-dd="' + g + '"] [data-dd-n]').forEach(function (el) { el.textContent = sel[g].length || ""; el.hidden = !sel[g].length; });
    });
    var more = ["feel", "solo", "mat"].reduce(function (n, g) { return n + sel[g].length; }, 0);
    $$("[data-more-n]").forEach(function (el) { el.textContent = more || ""; el.hidden = !more; });
    $$("[data-active]").forEach(function (el) {
      el.innerHTML = chips.join("") + (chips.length ? '<button type="button" class="clear-all" data-clear>Clear all</button>' : "");
    });
    $$("input[data-f]").forEach(function (i) { i.checked = sel[i.dataset.f].indexOf(i.value) >= 0; });
    document.dispatchEvent(new Event("mock:applied"));
  }
  document.addEventListener("change", function (ev) {
    var i = ev.target;
    if (i.matches("input[data-f]")) {
      var a = sel[i.dataset.f], k = a.indexOf(i.value);
      if (i.checked && k < 0) a.push(i.value); else if (!i.checked && k >= 0) a.splice(k, 1);
      apply();
    }
    if (i.matches("[data-sort]")) { sort = i.value; apply(); }
  });
  document.addEventListener("click", function (ev) {
    var u = ev.target.closest("[data-unset]");
    if (u) { var p = u.dataset.unset.split(":"); sel[p[0]].splice(sel[p[0]].indexOf(p[1]), 1); apply(); }
    if (ev.target.closest("[data-clear]")) { Object.keys(sel).forEach(function (g) { sel[g] = []; }); apply(); }
    // dropdowns
    var dd = ev.target.closest("[data-dd-btn]");
    $$("[data-dd]").forEach(function (d) {
      var open = dd && d.contains(dd) ? !d.classList.contains("open") : (d.contains(ev.target) && d.classList.contains("open"));
      d.classList.toggle("open", open);
      var b = $("[data-dd-btn]", d); if (b) b.setAttribute("aria-expanded", open ? "true" : "false");
    });
    // drawer
    if (ev.target.closest("[data-open-drawer]")) document.documentElement.classList.add("drawer-open");
    if (ev.target.closest("[data-close-drawer]")) document.documentElement.classList.remove("drawer-open");
  });
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      document.documentElement.classList.remove("drawer-open");
      $$("[data-dd].open").forEach(function (d) { d.classList.remove("open"); });
    }
  });

  /* ---- carousel: the shortlist, starting on a random workshop each visit ---- */
  function carousel(root) {
    var slides = $$("[data-slide]", root), dots = $("[data-dots]", root), i = Math.floor(Math.random() * slides.length), timer;
    if (dots) dots.innerHTML = slides.map(function (s, k) {
      return '<button type="button" data-dot="' + k + '"><span class="sr">Show featured workshop ' + (k + 1) + "</span></button>";
    }).join("");
    function go(n) {
      i = (n + slides.length) % slides.length;
      slides.forEach(function (s, k) { s.classList.toggle("on", k === i); s.setAttribute("aria-hidden", k === i ? "false" : "true"); });
      $$("[data-dot]", root).forEach(function (d, k) { d.setAttribute("aria-current", k === i ? "true" : "false"); });
      root.style.setProperty("--i", i);
      root.style.setProperty("--slide-bg", M.featured[i].c.bg);
    }
    var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    function play() { if (!still) { clearInterval(timer); timer = setInterval(function () { go(i + 1); }, 6000); } }
    root.addEventListener("mouseenter", function () { clearInterval(timer); });
    root.addEventListener("mouseleave", play);
    root.addEventListener("focusin", function () { clearInterval(timer); });
    root.addEventListener("click", function (ev) {
      var d = ev.target.closest("[data-dot]");
      if (d) go(+d.dataset.dot);
      if (ev.target.closest("[data-prev]")) go(i - 1);
      if (ev.target.closest("[data-next]")) go(i + 1);
    });
    go(i); play();
  }

  M.init = function (t) {
    var grid = $("[data-grid]");
    if (grid) grid.innerHTML = W.map(function (w) { return t.tile(w); }).join("");
    var car = $("[data-carousel]");
    if (car) { $("[data-slides]", car).innerHTML = M.featured.map(function (w, k) { return t.slide(w, k); }).join(""); carousel(car); }
    $$("[data-options]").forEach(function (el) { el.innerHTML = M.optionsHTML(el.dataset.options, el.dataset.optClass); });
    setMode(mode);
    syncBag();
  };
})();
