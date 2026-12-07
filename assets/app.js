/* Workshop Library: teach/learn switch, filters and search, and the My class list.
   Everything kept in this browser only; the site works without it. */
(function () {
  "use strict";
  var root = document.body.getAttribute("data-root") || "";
  var MODE_KEY = "wr-teaching-mode";
  var CLASS_KEY = "wr-teaching-class";

  function load(key, fallback) {
    try { var v = localStorage.getItem(key); return v === null ? fallback : JSON.parse(v); }
    catch (e) { return fallback; }
  }
  function save(key, value) {
    try { localStorage.setItem(key, JSON.stringify(value)); } catch (e) { /* private mode: keep going */ }
  }
  function $(sel, el) { return (el || document).querySelector(sel); }
  function $$(sel, el) { return Array.prototype.slice.call((el || document).querySelectorAll(sel)); }

  /* ---------- header: phone menu, and its height for the sticky filter bar ---------- */
  var head = $("header.site"), menu = $(".menu");
  function headH() { if (head) document.documentElement.style.setProperty("--head-h", head.offsetHeight + "px"); }
  headH(); window.addEventListener("resize", headH);
  if (menu) {
    document.addEventListener("click", function (ev) { if (menu.open && !menu.contains(ev.target)) menu.open = false; });
    document.addEventListener("keydown", function (ev) { if (ev.key === "Escape" && menu.open) { menu.open = false; $("summary", menu).focus(); } });
  }

  /* ---------- teach / learn ---------- */
  var mode = document.documentElement.getAttribute("data-mode") === "learn" ? "learn" : "teach";
  var modeListeners = [];
  function setMode(m, user) {
    mode = m;
    document.documentElement.setAttribute("data-mode", m);
    $$("[data-mode-btn]").forEach(function (b) {
      b.setAttribute("aria-pressed", b.getAttribute("data-mode-btn") === m ? "true" : "false");
    });
    if (user) { try { localStorage.setItem(MODE_KEY, m); } catch (e) {} }
    modeListeners.forEach(function (fn) { fn(m, user); });
  }
  $$("[data-mode-btn]").forEach(function (b) {
    b.addEventListener("click", function () { setMode(b.getAttribute("data-mode-btn"), true); });
  });

  /* ---------- my class list ---------- */
  function getClass() { var c = load(CLASS_KEY, []); return Array.isArray(c) ? c : []; }
  function setClass(list) { save(CLASS_KEY, list); syncClass(); }
  function syncClass() {
    var list = getClass();
    $$("[data-class-count]").forEach(function (el) {
      if (el.textContent !== String(list.length) && list.length) { el.classList.remove("bump"); void el.offsetWidth; el.classList.add("bump"); }
      el.textContent = list.length; el.hidden = list.length === 0;
    });
    $$("[data-add]").forEach(function (b) {
      b.setAttribute("aria-pressed", list.indexOf(b.getAttribute("data-add")) >= 0 ? "true" : "false");
    });
  }
  document.addEventListener("click", function (ev) {
    var b = ev.target.closest && ev.target.closest("[data-add]");
    if (b) {
      var slug = b.getAttribute("data-add"), list = getClass(), i = list.indexOf(slug);
      if (i >= 0) list.splice(i, 1); else list.push(slug);
      setClass(list);
      return;
    }
    var all = ev.target.closest && ev.target.closest("[data-add-all]");
    if (all) {
      var add = all.getAttribute("data-add-all").split(" "), cur = getClass();
      add.forEach(function (s) { if (cur.indexOf(s) < 0) cur.push(s); });
      setClass(cur);
      all.textContent = "Added to my class";
    }
  });

  /* ---------- featured carousel: the shortlist, starting on a random workshop each visit ---------- */
  var car = $("[data-carousel]");
  if (car) {
    var slides = $$("[data-slide]", car);
    if (slides.length > 1) {
      var ctl = $("[data-car-ctl]", car), dots = $("[data-dots]", car), cur = 0, timer = null;
      dots.innerHTML = slides.map(function (s, k) {
        var name = $("h2", s).textContent;
        return '<button type="button" data-dot="' + k + '"><span class="sr">Show ' + name.replace(/[<&"]/g, "") + "</span></button>";
      }).join("");
      ctl.hidden = false;
      var go = function (n) {
        cur = (n + slides.length) % slides.length;
        slides.forEach(function (s, k) { s.classList.toggle("on", k === cur); });
        $$("[data-dot]", car).forEach(function (d, k) { d.setAttribute("aria-current", k === cur ? "true" : "false"); });
        car.style.setProperty("--slide-bg", getComputedStyle(slides[cur]).getPropertyValue("--bg"));
      };
      var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      var play = function () { clearInterval(timer); if (!still) timer = setInterval(function () { go(cur + 1); }, 6000); };
      var stop = function () { clearInterval(timer); };
      car.addEventListener("mouseenter", stop);
      car.addEventListener("mouseleave", play);
      car.addEventListener("focusin", stop);
      car.addEventListener("click", function (ev) {
        var d = ev.target.closest("[data-dot]");
        if (d) go(+d.getAttribute("data-dot"));
        if (ev.target.closest("[data-prev]")) go(cur - 1);
        if (ev.target.closest("[data-next]")) go(cur + 1);
      });
      go(Math.floor(Math.random() * slides.length));
      play();
    }
  }

  /* ---------- library: filters, search and sort ---------- */
  var lib = $("#library");
  if (lib) {
    var form = $(".filter-form", lib);
    var grid = $("[data-grid]", lib);
    var cards = $$(".tile", grid);
    var empty = $("[data-empty]", lib);
    var activeEl = $("[data-active]", lib);
    var q = $("input[name=q]", form);
    var sortSel = $("select[name=sort]", form);
    var groups = ["time", "size", "series", "tag", "alone", "mat"];
    var more = ["tag", "alone", "mat"];
    var search = null, searchLoading = false;

    function loadSearch() {
      if (search || searchLoading) return;
      searchLoading = true;
      fetch(root + "data/search.json").then(function (r) { return r.json(); })
        .then(function (d) { search = d; apply(); })
        .catch(function () { search = {}; });
    }
    function textOf(card) {
      var slug = card.getAttribute("data-slug");
      if (search && search[slug]) return search[slug];
      return card.textContent.toLowerCase();
    }
    function selected(name) {
      return $$("input[name=" + name + "]:checked", form).map(function (i) { return i.value; });
    }
    function matches(card, name, vals) {
      if (!vals.length) return true;
      var have = (card.getAttribute("data-" + name) || "").split(" ");
      if (name === "size" && have.indexOf("any") >= 0) return true;
      return vals.some(function (v) { return have.indexOf(v) >= 0; });
    }
    function order() {
      var by = sortSel.value;
      var sorted = cards.slice().sort(function (a, b) {
        if (mode === "learn") {
          var d = (b.getAttribute("data-alone") === "1") - (a.getAttribute("data-alone") === "1");
          if (d) return d;
        }
        if (by === "short") { var m = a.getAttribute("data-min") - b.getAttribute("data-min"); if (m) return m; }
        if (by === "az") return a.getAttribute("data-name") < b.getAttribute("data-name") ? -1 : 1;
        return a.getAttribute("data-i") - b.getAttribute("data-i");
      });
      sorted.forEach(function (c) { grid.appendChild(c); });
    }
    function labelOf(input) { return $("span", input.parentNode).textContent; }
    function apply() {
      var terms = q.value.toLowerCase().trim().split(/\s+/).filter(Boolean);
      if (terms.length) loadSearch();
      var sel = {};
      groups.forEach(function (g) { sel[g] = selected(g); });
      var n = 0;
      cards.forEach(function (c) {
        var ok = groups.every(function (g) { return matches(c, g, sel[g]); });
        if (ok && terms.length) {
          var t = textOf(c);
          ok = terms.every(function (w) { return t.indexOf(w) >= 0; });
        }
        c.hidden = !ok;
        if (ok) n++;
      });
      $$("[data-shown]", lib).forEach(function (el) { el.textContent = n; });
      empty.hidden = n > 0;
      // counts on the dropdowns and the More filters button, and chips for every active filter
      $$("[data-dd]", form).forEach(function (d) {
        var k = sel[d.getAttribute("data-dd")].length, b = $("[data-n]", d);
        b.textContent = k; b.hidden = !k;
      });
      var m = more.reduce(function (t, g) { return t + sel[g].length; }, 0), mb = $("[data-more-n]", form);
      mb.textContent = m; mb.hidden = !m;
      var chips = $$("input[type=checkbox]:checked", form).map(function (i) {
        return '<button type="button" class="chip-x" data-unset="' + i.name + ":" + i.value + '">' + labelOf(i).replace(/[<&]/g, "") +
          '<span aria-hidden="true">×</span><span class="sr"> (remove filter)</span></button>';
      });
      if (terms.length) chips.unshift('<button type="button" class="chip-x" data-unset="q:">“' + q.value.trim().replace(/[<&"]/g, "") + '”<span aria-hidden="true">×</span><span class="sr"> (clear search)</span></button>');
      activeEl.innerHTML = chips.length ? chips.join("") + '<button type="button" class="link-btn" data-clear>Clear all</button>' : "";
      var p = new URLSearchParams();
      if (q.value.trim()) p.set("q", q.value.trim());
      groups.forEach(function (g) { if (sel[g].length) p.set(g, sel[g].join(",")); });
      if (sortSel.value) p.set("sort", sortSel.value);
      var qs = p.toString();
      history.replaceState(null, "", location.pathname + (qs ? "?" + qs : ""));
    }
    function clearAll() {
      $$("input[type=checkbox]", form).forEach(function (i) { i.checked = false; });
      q.value = "";
      apply();
    }
    // read filters from the address, e.g. ?tag=fun from a workshop page
    var params = new URLSearchParams(location.search);
    groups.forEach(function (g) {
      (params.get(g) || "").split(",").filter(Boolean).forEach(function (v) {
        var box = $("input[name=" + g + "][value='" + v.replace(/[^a-z0-9-]/gi, "") + "']", form);
        if (box) box.checked = true;
      });
    });
    if (params.get("q")) q.value = params.get("q");
    if (/^(short|az)$/.test(params.get("sort") || "")) sortSel.value = params.get("sort");
    form.addEventListener("input", apply);
    form.addEventListener("change", function (ev) { if (ev.target === sortSel) order(); apply(); });
    lib.addEventListener("click", function (ev) {
      var u = ev.target.closest("[data-unset]");
      if (u) {
        var parts = u.getAttribute("data-unset").split(":");
        if (parts[0] === "q") q.value = "";
        else { var box = $("input[name=" + parts[0] + "][value='" + parts[1] + "']", form); if (box) box.checked = false; }
        apply();
      }
      if (ev.target.closest("[data-clear]")) clearAll();
    });

    // dropdowns: one open at a time, closed by a click outside or Escape
    var dds = $$("[data-dd]", form);
    dds.forEach(function (d) {
      d.addEventListener("toggle", function () {
        if (d.open) dds.forEach(function (o) { if (o !== d) o.open = false; });
        // keep the menu on screen: open it leftward when it would run past the right edge
        var m = $(".dd-menu", d);
        if (d.open && m) { m.classList.remove("flip"); if (m.getBoundingClientRect().right > innerWidth - 12) m.classList.add("flip"); }
      });
    });
    document.addEventListener("click", function (ev) {
      dds.forEach(function (d) { if (d.open && !d.contains(ev.target)) d.open = false; });
    });
    document.addEventListener("keydown", function (ev) {
      if (ev.key === "Escape") dds.forEach(function (d) { if (d.open) { d.open = false; $("summary", d).focus(); } });
    });

    // More filters drawer
    var drawer = $("[data-drawer]", form), opener = $("[data-open-drawer]", form);
    function openDrawer() {
      document.documentElement.classList.add("drawer-open");
      opener.setAttribute("aria-expanded", "true");
      setTimeout(function () { $("input", drawer).focus(); }, 50);
    }
    function closeDrawer() {
      if (!document.documentElement.classList.contains("drawer-open")) return;
      document.documentElement.classList.remove("drawer-open");
      opener.setAttribute("aria-expanded", "false");
      opener.focus();
    }
    opener.setAttribute("aria-expanded", "false");
    opener.addEventListener("click", openDrawer);
    $$("[data-close-drawer]", lib).forEach(function (b) { b.addEventListener("click", closeDrawer); });
    document.addEventListener("keydown", function (ev) {
      if (ev.key !== "Escape") return;
      dds.forEach(function (d) { if (d.open) { d.open = false; $("summary", d).focus(); } });
      closeDrawer();
    });

    modeListeners.push(function () { order(); });
    order();
    apply();
  }

  /* ---------- workshop page ---------- */
  var wpage = $("[data-workshop]");
  if (wpage) {
    var learnSec = $(".learn", wpage), runSec = $(".run", wpage), guideSec = $(".guide", wpage);
    var placeWorkshop = function (m, user) {
      if (m === "learn") runSec.parentNode.insertBefore(learnSec, runSec);
      else guideSec.parentNode.insertBefore(learnSec, guideSec.nextSibling);
      $$("details[data-open-in]", wpage).forEach(function (d) {
        d.open = d.getAttribute("data-open-in") === m;
      });
    };
    modeListeners.push(placeWorkshop);
    placeWorkshop(mode, false);
  }

  /* ---------- my class page ---------- */
  var mine = $("[data-my-class]");
  if (mine) {
    var listEl = $("[data-list]", mine), foot = $("[data-foot]", mine), status = $("[data-status]", mine);
    var data = null;
    var esc = function (s) {
      return String(s).replace(/[&<>"']/g, function (c) {
        return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
      });
    };
    var fmt = function (m) {
      var h = Math.floor(m / 60), r = m % 60;
      return h ? h + " hr" + (r ? " " + r + " min" : "") : r + " min";
    };
    var render = function () {
      var list = getClass().filter(function (s) { return data[s]; });
      $("[data-empty]", mine).hidden = list.length > 0;
      foot.hidden = list.length === 0;
      listEl.innerHTML = "";
      var total = 0, days = false;
      list.forEach(function (slug, i) {
        var w = data[slug];
        if (w.minutes === null) days = true; else total += w.minutes;
        var li = document.createElement("li");
        var steps = w.steps.map(function (s) {
          return "<li>" + esc(s.title) + " <span>(" + esc(s.time) + ")</span></li>";
        }).join("");
        li.innerHTML =
          '<span class="swatch" style="background:' + esc(w.color) + '" aria-hidden="true"></span>' +
          '<div><a href="' + root + "w/" + esc(slug) + '/"><b>' + esc(w.name) + "</b></a>" +
          '<p class="meta">' + esc(w.series) + " · " + esc(w.time) + " · " + esc(w.size) + " · " + esc(w.mode) + "</p>" +
          '<ol class="steps-mini">' + steps + "</ol></div>" +
          '<div class="row-actions">' +
          '<button type="button" data-move="-1" aria-label="Move ' + esc(w.name) + ' up"' + (i === 0 ? " disabled" : "") + ">↑</button>" +
          '<button type="button" data-move="1" aria-label="Move ' + esc(w.name) + ' down"' + (i === list.length - 1 ? " disabled" : "") + ">↓</button>" +
          '<button type="button" data-remove aria-label="Remove ' + esc(w.name) + '">Remove</button></div>';
        li.setAttribute("data-slug", slug);
        listEl.appendChild(li);
      });
      $("[data-total]", mine).textContent = fmt(total) + (days ? ", plus multi-day workshops" : "");
    };
    listEl.addEventListener("click", function (ev) {
      var li = ev.target.closest("li[data-slug]");
      if (!li) return;
      var slug = li.getAttribute("data-slug"), list = getClass(), i = list.indexOf(slug);
      if (ev.target.hasAttribute("data-remove")) { list.splice(i, 1); }
      else if (ev.target.hasAttribute("data-move")) {
        var j = i + Number(ev.target.getAttribute("data-move"));
        if (j < 0 || j >= list.length) return;
        list.splice(j, 0, list.splice(i, 1)[0]);
      } else return;
      setClass(list);
      render();
    });
    $("[data-clear-class]", mine).addEventListener("click", function () { setClass([]); render(); });
    $("[data-print]", mine).addEventListener("click", function () { window.print(); });
    $("[data-zip]", mine).addEventListener("click", function () {
      var btn = this;
      var list = getClass().filter(function (s) { return data[s] && data[s].pptx; });
      if (!list.length) return;
      btn.disabled = true;
      status.textContent = "Collecting " + list.length + " decks…";
      var go = function () {
        var zip = new window.JSZip();
        var plan = ["My class", ""];
        Promise.all(list.map(function (slug, i) {
          var w = data[slug], num = String(i + 1).padStart(2, "0");
          plan.push(num + "  " + w.name + "  (" + w.time + ")");
          return fetch(root + w.pptx).then(function (r) {
            if (!r.ok) throw new Error(w.name);
            return r.blob();
          }).then(function (b) { zip.file(num + "-" + slug + ".pptx", b); });
        })).then(function () {
          plan.push("", "Total: " + $("[data-total]", mine).textContent);
          zip.file("00-run-of-show.txt", plan.join("\n"));
          return zip.generateAsync({ type: "blob" });
        }).then(function (blob) {
          var a = document.createElement("a");
          a.href = URL.createObjectURL(blob);
          a.download = "my-class-slides.zip";
          document.body.appendChild(a); a.click(); a.remove();
          setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
          status.textContent = "Downloaded " + list.length + " decks.";
        }).catch(function (e) {
          status.textContent = "One deck didn't download (" + e.message + "). Try again, or download decks from each workshop page.";
        }).then(function () { btn.disabled = false; });
      };
      if (window.JSZip) { go(); return; }
      var s = document.createElement("script");
      s.src = "https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js";
      s.onload = go;
      s.onerror = function () { status.textContent = "Couldn't load the zip tool. Download decks from each workshop page."; btn.disabled = false; };
      document.head.appendChild(s);
    });
    fetch(root + "data/workshops.json").then(function (r) { return r.json(); }).then(function (d) {
      data = {};
      d.forEach(function (w) { data[w.slug] = w; });
      render();
    }).catch(function () {
      $("[data-empty]", mine).textContent = "The workshop list didn't load. Refresh the page to try again.";
    });
  }

  setMode(mode, false);
  syncClass();
  window.addEventListener("storage", syncClass);
})();
