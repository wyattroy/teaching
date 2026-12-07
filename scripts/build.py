#!/usr/bin/env python3
"""Build the Workshop Library site from content/.

    python3 scripts/build.py           # pages and data, from content/ (Python standard library only)
    python3 scripts/build.py --decks   # also remake decks/*.pptx, decks/*.pdf and img/ slide previews
                                       # (needs python-pptx, Pillow, LibreOffice and pdftoppm,
                                       #  plus the Montserrat and Lato fonts installed)

Every link the build writes is relative, so the site works from any folder,
such as wyattroy.com/teaching/.
"""
import glob, html, json, os, re, shutil, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, "content")
LICENSE_NAME = "CC BY-NC-SA 4.0"
LICENSE_URL = "https://creativecommons.org/licenses/by-nc-sa/4.0/"
AUTHOR_URL = "https://wyattroy.com"
TYPE = {"talk": "I talk", "you": "You do", "share": "We share"}

esc = lambda s: html.escape(str(s), quote=True)


# ---------- reading content ----------

def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def secs(t):
    parts = [int(x) for x in t.split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def minutes(w):
    """Total minutes, or None for a workshop that runs over days."""
    if any(s["time"].startswith("Day") for s in w["steps"]):
        return None
    try:
        return round(secs(w["total"]) / 60)
    except ValueError:
        return None


def fmt_minutes(m):
    if m is None:
        return "Several days"
    h, mm = divmod(m, 60)
    if not h:
        return f"{mm} min"
    return f"{h} hr" + (f" {mm} min" if mm else "")


def time_key(m):
    if m is None or m > 60:
        return "long"
    if m < 5:
        return "t5"
    if m <= 15:
        return "t15"
    if m <= 30:
        return "t30"
    return "t60"


def size_keys(w):
    size = w["size"].lower()
    if "any" in size:
        return ["any"]
    keys = []
    if "pair" in size or "two" in size or "pair" in w["mode"].lower():
        keys.append("pairs")
    if re.search(r"whole|class|room|everyone|about \d{2,}", size):
        keys.append("whole")
    elif re.search(r"group|three|four|table|team|small|breakout|of [3-6]\b", size):
        keys.append("small")
    return keys or ["any"]


def works_alone(w):
    """True when one person can run the whole workshop with no partner or group."""
    m = w["mode"].lower()
    if m.startswith("solo") and " or " in m:
        return True
    return not re.search(r"pair|group|team|three|partner|class|one on one|mentor", m)


MATS = [
    ("none", r"\bnothing\b|no materials|just people|no supplies"),
    ("paper", r"paper|pen\b|pens\b|pencil|marker|sticky|post-it|index card|notebook|whiteboard"),
    ("bag", r"\bbag|pocket|have with them|on them|what people have|own things|everyday object"),
    # a device each person uses; the room's projector or shared screen is "screen" below
    ("device", r"laptop|phone|computer|figma|online|zoom|tablet|camera|shared doc|paper or a screen"),
    ("screen", r"projector|screen"),
    ("print", r"print"),
]
MAT_LABEL = {"none": "Nothing", "paper": "Paper and pen", "bag": "Things from your bag",
             "device": "Phone or laptop", "screen": "Projector or screen", "print": "Printouts",
             "supplies": "Other supplies"}


def mat_keys(w):
    s = w["materials"].lower()
    keys = [k for k, rx in MATS if re.search(rx, s)]
    if "screen" in keys and re.search(r"no screen|paper or a screen", s):
        keys.remove("screen")
    # "nothing" means participants need nothing; the room's projector doesn't change that
    if "none" in keys and len([k for k in keys if k != "screen"]) > 1 and not s.startswith("nothing"):
        keys.remove("none")
    if not keys:
        keys = ["supplies"]
    return keys


def load():
    series = json.load(open(os.path.join(CONTENT, "series.json")))
    by_name = {s["name"]: s for s in series}
    ws = []
    for f in sorted(glob.glob(os.path.join(CONTENT, "workshops", "*.json"))):
        for w in json.load(open(f)):
            w = dict(w)
            w["slug"] = os.path.splitext(os.path.basename(w["out"]))[0]
            s = by_name.get(w["series"])
            if not s:
                sys.exit(f"{w['slug']}: series {w['series']!r} is not in content/series.json")
            w["s"] = s
            m = re.search(r"workshop (\d+)(?: of (\d+))?", w.get("seq", ""), re.I)
            nn = re.search(r"-(\d\d)-", w["slug"])
            w["n"] = int(m.group(1)) if m else int(nn.group(1)) if nn else 0
            w["of"] = int(m.group(2)) if m and m.group(2) else None
            w["min"] = minutes(w)
            w["tags_list"] = [t.strip() for t in w["tags"].split("·") if t.strip()]
            w["alone"] = works_alone(w)
            w["sizes"] = size_keys(w)
            w["mats"] = mat_keys(w)
            ws.append(w)
    order = {s["slug"]: i for i, s in enumerate(series)}
    ws.sort(key=lambda w: (order[w["s"]["slug"]], w["n"], w["slug"]))
    slugs = [w["slug"] for w in ws]
    dupes = {x for x in slugs if slugs.count(x) > 1}
    if dupes:
        sys.exit(f"duplicate workshop files: {sorted(dupes)}")
    for s in series:
        s["workshops"] = [w for w in ws if w["s"] is s]
    sylls = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(CONTENT, "syllabuses", "*.json")))]
    return series, ws, sylls


# ---------- page frame ----------

FAVICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E"
           "%3Ccircle cx='16' cy='16' r='14' fill='%23D2401C'/%3E%3Cpath d='M16 7v9l6 4' stroke='white' "
           "stroke-width='3' fill='none' stroke-linecap='round'/%3E%3C/svg%3E")


def page(title, body, root, desc="", here=""):
    def nav(href, label, key):
        cur = ' aria-current="page"' if key == here else ""
        return f'<a href="{root}{href}"{cur}>{label}</a>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Lato:ital,wght@0,400;0,700;1,400&family=Montserrat:wght@600;700&display=swap">
<link rel="stylesheet" href="{root}assets/style.css">
<script>try{{document.documentElement.dataset.mode=localStorage.getItem("wr-teaching-mode")==="learn"?"learn":"teach"}}catch(e){{document.documentElement.dataset.mode="teach"}}</script>
</head>
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="site">
  <div class="wrap bar">
    <a class="brand" href="{root}">Workshop Library</a>
    <nav class="nav" aria-label="Site">
      {nav("series/", "Series", "series")}
      {nav("syllabuses/", "Syllabuses", "syllabuses")}
      {nav("my-class/", 'My class <span class="count" data-class-count hidden></span>', "my-class")}
    </nav>
    <div class="mode" role="group" aria-label="Show workshops for">
      <span class="mode-label">I want to</span>
      <button type="button" data-mode-btn="teach">teach</button>
      <button type="button" data-mode-btn="learn">learn</button>
    </div>
  </div>
</header>
<main id="main" class="wrap">
{body}
</main>
<footer class="site">
  <div class="wrap">
    <p>Workshops by <a href="{AUTHOR_URL}">Wyatt Roy</a>. Slides and text are shared under
    <a href="{LICENSE_URL}" rel="license">{LICENSE_NAME}</a>: use and adapt them with credit, not for profit,
    and share your version the same way.</p>
  </div>
</footer>
<script src="{root}assets/app.js" defer></script>
</body>
</html>
"""


def write(rel, text):
    path = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)


def chips(items):
    return "".join(f"<li>{esc(x)}</li>" for x in items)


def tag_links(w, root):
    return "".join(f'<li><a href="{root}?tag={esc(slugify(t))}">{esc(t)}</a></li>' for t in w["tags_list"])


def add_button(w):
    return (f'<button type="button" class="add" data-add="{esc(w["slug"])}" aria-pressed="false">'
            f'<span class="add-off">Add to my class</span><span class="add-on">In my class</span></button>')


def card(w, root, i):
    s = w["s"]
    of = f" of {w['of']}" if w["of"] else ""
    pos = f"Workshop {w['n']}{of}" if s["slug"] != "standalone" else "Standalone"
    attrs = {
        "data-slug": w["slug"], "data-i": i, "data-series": s["slug"], "data-time": time_key(w["min"]),
        "data-size": " ".join(w["sizes"]), "data-alone": "1" if w["alone"] else "0",
        "data-mat": " ".join(w["mats"]), "data-tag": " ".join(slugify(t) for t in w["tags_list"]),
    }
    a = " ".join(f'{k}="{esc(v)}"' for k, v in attrs.items())
    return f"""<article class="card s-{esc(s['slug'])}" {a}>
  <p class="kicker"><a href="{root}series/{esc(s['slug'])}/">{esc(s['name'])}</a> · {pos}</p>
  <h3><a href="{root}w/{esc(w['slug'])}/">{esc(w['name'])}</a></h3>
  <p class="goal">{esc(w['goal'])}</p>
  <p class="facts"><span>{esc(w['time'])}</span><span>{esc(w['size'])}</span><span>{esc(w['mode'])}</span></p>
  <p class="needs-group">Needs other people</p>
  <ul class="tags">{chips(w['tags_list'])}</ul>
  {add_button(w)}
</article>"""


# ---------- pages ----------

def filter_group(name, legend, options, counts):
    opts = "".join(
        f'<label class="chip"><input type="checkbox" name="{name}" value="{esc(v)}">'
        f'<span>{esc(label)} <small>{counts.get(v, 0)}</small></span></label>'
        for v, label in options if counts.get(v, 0))
    return f'<fieldset><legend>{esc(legend)}</legend><div class="chips">{opts}</div></fieldset>'


def index_page(series, ws):
    root = ""
    def count(fn):
        c = {}
        for w in ws:
            for k in fn(w):
                c[k] = c.get(k, 0) + 1
        return c
    tags = []
    for w in ws:
        for t in w["tags_list"]:
            if t not in tags:
                tags.append(t)
    groups = [
        filter_group("time", "Time", [("t5", "Under 5 min"), ("t15", "5–15 min"), ("t30", "15–30 min"),
                                      ("t60", "30–60 min"), ("long", "Over an hour")], count(lambda w: [time_key(w["min"])])),
        filter_group("size", "Group size", [("any", "Any size"), ("pairs", "Pairs"), ("small", "Small groups"),
                                            ("whole", "Whole class")], count(lambda w: w["sizes"])),
        filter_group("alone", "Solo or group", [("1", "Works alone"), ("0", "Needs other people")],
                     count(lambda w: ["1" if w["alone"] else "0"])),
        filter_group("mat", "Materials", list(MAT_LABEL.items()), count(lambda w: w["mats"])),
        filter_group("series", "Topic", [(s["slug"], s["name"]) for s in series if s["workshops"]],
                     count(lambda w: [w["s"]["slug"]])),
        filter_group("tag", "Qualities", [(slugify(t), t) for t in tags], count(lambda w: [slugify(t) for t in w["tags_list"]])),
    ]
    n = len(ws)
    body = f"""<section class="hero">
  <h1>Workshop Library</h1>
  <p class="lede">{n} hands-on design workshops by Wyatt Roy, most from courses at Wentworth Institute of
  Technology and Harvard GSD. Every workshop comes with free slides, timings and a facilitator script,
  and a way to try the workshop on your own.</p>
  <p class="mode-note teach-only">Showing the facilitator's view. Switch to <b>learn</b> above to see what you can do alone.</p>
  <p class="mode-note learn-only">Workshops you can do alone come first. Each page opens on how to try the workshop on your own.</p>
</section>
<div class="library" id="library">
  <details class="filters" open>
    <summary>Filters</summary>
    <form class="filter-form" role="search" onsubmit="return false">
      <label class="search"><span class="sr">Search workshops</span>
        <input type="search" name="q" placeholder="Search: paper, interviews, failure…" autocomplete="off"></label>
      {''.join(groups)}
      <button type="button" class="clear" data-clear hidden>Clear filters</button>
    </form>
  </details>
  <section class="results" aria-label="Workshops">
    <p class="result-count" aria-live="polite"><span data-shown>{n}</span> of {n} workshops</p>
    <div class="grid" data-grid>
{chr(10).join(card(w, root, i) for i, w in enumerate(ws))}
    </div>
    <p class="empty" data-empty hidden>No workshop matches all of these. Try removing a filter.</p>
  </section>
</div>"""
    write("index.html", page("Workshop Library | Wyatt Roy", body, root,
                             f"{n} design workshops with free slides, timings and a facilitator script."))


def timeline(w):
    total = sum(secs(s["time"]) if ":" in s["time"] else 0 for s in w["steps"])
    out = []
    for s in w["steps"]:
        flex = secs(s["time"]) if ":" in s["time"] and total else 1
        out.append(f'<span class="seg t-{s["type"]}" style="flex:{flex}" title="{esc(s["short"])}, {esc(s["time"])}"></span>')
    return f'<div class="timeline" aria-hidden="true">{"".join(out)}</div>'


def step_body(s):
    if s.get("grid"):
        g = s["grid"]
        hl = g.get("highlight")
        head = "".join(f"<th scope='col'>{esc(c)}</th>" for c in g["cols"])
        rows = ""
        for r, label in enumerate(g["rows"]):
            cells = "".join(
                f"<td{' class=hl' if hl == [r, c] else ''}>{esc(x)}</td>" for c, x in enumerate(g["cells"][r]))
            rows += f"<tr><th scope='row'>{esc(label)}</th>{cells}</tr>"
        return f'<table class="grid2"><thead><tr><td></td>{head}</tr></thead><tbody>{rows}</tbody></table>'
    return f'<ul>{chips(s.get("body", []))}</ul>'


def fmt_step_time(t):
    if not t or ":" not in t:
        return t
    p = [int(x) for x in t.split(":")]
    sec = p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    out = (f"{h} hr " if h else "") + (f"{m} min" if m else "")
    return (out + (f" {s} sec" if s else "")).strip()


def size_of(path):
    try:
        kb = os.path.getsize(os.path.join(ROOT, path)) / 1024
        return f"{kb / 1024:.1f} MB" if kb > 1024 else f"{kb:.0f} KB"
    except OSError:
        return ""


def workshop_page(w, prev, nxt, ws_by_name):
    root = "../../"
    s = w["s"]
    of = f" of {w['of']}" if w["of"] else ""
    pos = f"Workshop {w['n']}{of}" if s["slug"] != "standalone" else "Standalone workshop"
    pn = []
    if prev:
        pn.append(f'<a class="prev" href="../{esc(prev["slug"])}/"><span>Previous</span> {esc(prev["name"])}</a>')
    if nxt:
        pn.append(f'<a class="next" href="../{esc(nxt["slug"])}/"><span>Next</span> {esc(nxt["name"])}</a>')
    steps = ""
    for i, st in enumerate(w["steps"], 1):
        steps += f"""<li class="step t-{st['type']}">
  <div class="step-head"><span class="pill">{TYPE[st['type']]}</span><span class="step-time">{esc(fmt_step_time(st['time']))}</span><span class="who">{esc(st['who'])}</span></div>
  <h3>{esc(st['title'])}</h3>
  {step_body(st)}
</li>"""
    notes = "".join(f"<li><b>{esc(st['title'])}.</b> {esc(st['notes'])}</li>" for st in w["steps"])
    slides = sorted(glob.glob(os.path.join(ROOT, "img", w["slug"], "*.jpg")),
                    key=lambda p: int(re.sub(r"\D", "", os.path.basename(p)) or 0))
    strip = ""
    if slides:
        imgs = "".join(
            f'<li><img src="../../img/{esc(w["slug"])}/{os.path.basename(p)}" alt="Slide {k}" loading="lazy" width="480" height="270"></li>'
            for k, p in enumerate(slides, 1))
        strip = f'<ul class="slides">{imgs}</ul>'
    pptx, pdf = f"decks/{w['slug']}.pptx", f"decks/{w['slug']}.pdf"
    dl = []
    if os.path.exists(os.path.join(ROOT, pptx)):
        dl.append(f'<a class="btn" href="../../{pptx}" download>Slides (.pptx, {size_of(pptx)})</a>')
    if os.path.exists(os.path.join(ROOT, pdf)):
        dl.append(f'<a class="btn ghost" href="../../{pdf}">Slides (PDF, {size_of(pdf)})</a>')
    credit_line = w.get("part_of") if w.get("part_of") else "" if "part_of" in w else f"Part of {s['name']}: {w.get('seq', '')}."
    body = f"""<article class="workshop s-{esc(s['slug'])}" data-workshop="{esc(w['slug'])}">
<header class="w-head">
  <p class="kicker"><a href="../../series/{esc(s['slug'])}/">{esc(s['name'])}</a> · {pos}</p>
  <h1>{esc(w['name'])}</h1>
  <p class="lede">{esc(w['goal'])}</p>
  <dl class="facts-grid">
    <div><dt>Time</dt><dd>{esc(w['time'])}</dd></div>
    <div><dt>Group size</dt><dd>{esc(w['size'])}</dd></div>
    <div><dt>Format</dt><dd>{esc(w['mode'])}{'' if w['alone'] else ' <span class="needs">Needs other people</span>'}</dd></div>
    <div class="wide"><dt>Materials</dt><dd>{esc(w['materials'])}</dd></div>
  </dl>
  <ul class="tags">{tag_links(w, root)}</ul>
  <div class="actions">{add_button(w)}{''.join(dl)}</div>
</header>

<section class="run" id="run-of-show" aria-labelledby="h-run">
  <h2 id="h-run">Run of show <span class="total">{esc(fmt_minutes(w['min']) if w['min'] is not None else w['time'])}</span></h2>
  {timeline(w)}
  <p class="legend"><span class="pill t-talk">I talk</span> the facilitator explains · <span class="pill t-you">You do</span> everyone works · <span class="pill t-share">We share</span> the room compares</p>
  <ol class="steps">{steps}</ol>
</section>

<section class="guide" id="facilitator" aria-labelledby="h-guide">
  <details data-open-in="teach">
    <summary><h2 id="h-guide">Facilitator guide</h2></summary>
    <p>{esc(w['cover_notes'])}</p>
    <h3>Prep before class</h3>
    <ul>{chips(w['prep'])}</ul>
    <h3>What to say and watch for</h3>
    <ul class="notes">{notes}</ul>
    <h3>Make this workshop your own</h3>
    <ul>{chips(w['teach'])}</ul>
  </details>
</section>

<section class="learn" id="on-your-own" aria-labelledby="h-learn">
  <details data-open-in="learn">
    <summary><h2 id="h-learn">Learning on your own</h2></summary>
    <ul>{chips(w['learn'])}</ul>
  </details>
</section>

<section class="downloads" aria-labelledby="h-dl">
  <h2 id="h-dl">Slides</h2>
  <p>A short deck that runs the whole workshop: a cover, the workshop at a glance, prep and run of show,
  one slide per step with a timer, ways to adapt the workshop, and credits. The facilitator script is in the speaker notes.</p>
  {strip}
  <div class="actions">{''.join(dl)}</div>
</section>

<section class="credits" aria-labelledby="h-credits">
  <h2 id="h-credits">Credits</h2>
  <p>Made by <a href="{AUTHOR_URL}">Wyatt Roy</a>. {esc(w['first_run'])} {esc(credit_line)}</p>
  <p>Shared under <a href="{LICENSE_URL}" rel="license">{LICENSE_NAME}</a>.</p>
</section>

<nav class="prevnext" aria-label="More in {esc(s['name'])}">{''.join(pn)}</nav>
</article>"""
    write(f"w/{w['slug']}/index.html", page(f"{w['name']} | Workshop Library", body, root, w["goal"]))


def series_index(series):
    root = "../"
    items = ""
    for s in series:
        if not s["workshops"]:
            continue
        mins = [w["min"] for w in s["workshops"] if w["min"] is not None]
        items += f"""<li class="series-card s-{esc(s['slug'])}">
  <h2><a href="{esc(s['slug'])}/">{esc(s['name'])}</a></h2>
  <p class="where">{esc(s['where'])}</p>
  <p>{esc(s['desc'])}</p>
  <p class="facts"><span>{len(s['workshops'])} workshops</span><span>{fmt_minutes(sum(mins))} in all</span></p>
</li>"""
    body = f"""<section class="hero"><h1>Series</h1>
<p class="lede">Workshops grouped by the course or event they came from, in the order they ran.</p></section>
<ul class="series-list">{items}</ul>"""
    write("series/index.html", page("Series | Workshop Library", body, root, "Workshops grouped by course."))
    for s in series:
        if not s["workshops"]:
            continue
        root = "../../"
        rows = ""
        for w in s["workshops"]:
            pos = w["n"] if s["slug"] != "standalone" else ""
            rows += f"""<li><span class="n">{pos}</span><div><a href="../../w/{esc(w['slug'])}/">{esc(w['name'])}</a>
<p>{esc(w['goal'])}</p></div><span class="t">{esc(w['time'])}</span></li>"""
        ordered = s["slug"] != "standalone"
        note = ("<p class='small'>Numbers follow the original course order. Gaps are sessions that ran without slides, "
                "or ideas that never ran.</p>") if ordered else ""
        body = f"""<section class="hero s-{esc(s['slug'])}"><p class="kicker"><a href="../">Series</a></p>
<h1>{esc(s['name'])}</h1><p class="where">{esc(s['where'])}</p><p class="lede">{esc(s['desc'])}</p>
<div class="actions"><button type="button" class="btn" data-add-all="{esc(' '.join(w['slug'] for w in s['workshops']))}">Add all {len(s['workshops'])} to my class</button></div></section>
<ol class="series-rows">{rows}</ol>{note}"""
        write(f"series/{s['slug']}/index.html", page(f"{s['name']} | Workshop Library", body, root, s["desc"]))


def link_workshops(names, ws_by_name, root):
    out = []
    for n in names:
        w = ws_by_name.get(n.lower())
        out.append(f'<a href="{root}w/{esc(w["slug"])}/">{esc(n)}</a>' if w else esc(n))
    return out


def syllabus_pages(sylls, ws_by_name):
    items = "".join(f"""<li class="series-card">
  <p class="badge">{esc(y['status'])}</p>
  <h2><a href="{esc(y['slug'])}/">{esc(y['name'])}</a></h2>
  <p class="where">{esc(y['subtitle'])}</p><p>{esc(y['meta'])}</p></li>""" for y in sylls)
    body = f"""<section class="hero"><h1>Syllabuses</h1>
<p class="lede">Full courses built from workshops like the ones in this library. These are proposals: they haven't been taught yet.</p></section>
<ul class="series-list">{items}</ul>"""
    write("syllabuses/index.html", page("Syllabuses | Workshop Library", body, "../", "Course proposals."))
    root = "../../"
    for y in sylls:
        weeks = ""
        for wk in y["weeks"]:
            parts = []
            if wk.get("takeaway"):
                parts.append(f'<p class="takeaway">{esc(wk["takeaway"])}</p>')
            if wk.get("class"):
                parts.append(f'<h4>In class</h4><p>{esc(wk["class"])}</p>')
            if wk.get("topics"):
                parts.append(f'<h4>Topics</h4><ul>{chips(wk["topics"])}</ul>')
            if wk.get("workshops") and y["slug"] != "board-games":
                parts.append(f'<h4>Workshops</h4><ul>{chips(wk["workshops"])}</ul>')
            if wk.get("assignment"):
                parts.append(f'<h4>Assignment</h4><p>{esc(wk["assignment"])}</p>')
            if wk.get("assignments"):
                parts.append(f'<h4>Assignments</h4><ul>{chips(wk["assignments"])}</ul>')
            if wk.get("reading"):
                parts.append(f'<h4>Reading</h4><p>{esc(wk["reading"])}</p>')
            linked = wk.get("links", []) + (wk.get("workshops", []) if y["slug"] == "board-games" else [])
            found = [n for n in linked if n.lower() in ws_by_name]
            if found:
                parts.append(f'<p class="in-library">In the library: {", ".join(link_workshops(found, ws_by_name, root))}</p>')
            weeks += f'<li><h3><span class="n">Week {wk["n"]}</span> {esc(wk["title"])}</h3>{"".join(parts)}</li>'
        extra = ""
        if y.get("outcomes"):
            extra += f'<section><h2>What students learn</h2><ul>{chips(y["outcomes"])}</ul></section>'
        if y.get("grading"):
            rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>" for a, b in y["grading"])
            extra_g = f'<section><h2>Grading</h2><table class="plain">{rows}</table></section>'
        else:
            extra_g = ""
        premise = "".join(f"<p>{esc(p)}</p>" for p in y["premise"])
        body = f"""<article class="syllabus">
<section class="hero"><p class="kicker"><a href="../">Syllabuses</a> · <span class="badge">{esc(y['status'])}</span></p>
<h1>{esc(y['name'])}</h1><p class="where">{esc(y['subtitle'])}</p><p class="meta">{esc(y['meta'])}</p></section>
<section class="premise">{premise}</section>
{extra}
<section><h2>Week by week</h2><ol class="weeks">{weeks}</ol></section>
{extra_g}
<p class="small">A course proposal by <a href="{AUTHOR_URL}">Wyatt Roy</a>, shared under <a href="{LICENSE_URL}" rel="license">{LICENSE_NAME}</a>.</p>
</article>"""
        write(f"syllabuses/{y['slug']}/index.html",
              page(f"{y['name']} | Workshop Library", body, root, f"{y['name']}: {y['subtitle']}. A course proposal."))


def my_class_page():
    body = """<section class="hero"><h1>My class</h1>
<p class="lede">Collect workshops into a class plan, put them in order and download all the slides at once.
Your list stays in this browser.</p></section>
<div class="my-class" data-my-class>
  <p class="empty" data-empty>Your class is empty. Add workshops from the <a href="../">library</a>.</p>
  <ol class="class-list" data-list></ol>
  <div class="class-foot" data-foot hidden>
    <p class="total">Total time: <b data-total></b></p>
    <div class="actions">
      <button type="button" class="btn" data-zip>Download all slides (.zip)</button>
      <button type="button" class="btn ghost" data-print>Print run of show</button>
      <button type="button" class="btn ghost" data-clear-class>Clear list</button>
    </div>
    <p class="status" data-status aria-live="polite"></p>
  </div>
</div>"""
    write("my-class/index.html", page("My class | Workshop Library", body, "../",
                                      "Build a class from workshops in the library.", "my-class"))


def data_files(ws):
    out = []
    for w in ws:
        out.append({
            "slug": w["slug"], "name": w["name"], "series": w["s"]["name"], "seriesSlug": w["s"]["slug"],
            "n": w["n"], "of": w["of"], "goal": w["goal"], "time": w["time"], "minutes": w["min"],
            "size": w["size"], "mode": w["mode"], "alone": w["alone"], "materials": w["materials"],
            "tags": w["tags_list"],
            "steps": [{"type": s["type"], "title": s["title"], "time": s["time"], "who": s["who"]} for s in w["steps"]],
            "pptx": f"decks/{w['slug']}.pptx" if os.path.exists(os.path.join(ROOT, "decks", w["slug"] + ".pptx")) else None,
            "pdf": f"decks/{w['slug']}.pdf" if os.path.exists(os.path.join(ROOT, "decks", w["slug"] + ".pdf")) else None,
        })
    write("data/workshops.json", json.dumps(out, ensure_ascii=False, indent=1))
    search = {}
    for w in ws:
        bits = [w["name"], w["goal"], w["materials"], w["s"]["name"], w["tags"], w["cover_notes"], w["mode"], w["size"]]
        for s in w["steps"]:
            bits += [s["title"], s["notes"]] + s.get("body", [])
        bits += w["prep"] + w["teach"] + w["learn"]
        search[w["slug"]] = re.sub(r"\s+", " ", " ".join(bits)).lower()
    write("data/search.json", json.dumps(search, ensure_ascii=False))


# ---------- decks (optional) ----------

def build_decks(ws):
    gen = os.path.join(ROOT, "tools", "decks", "gen.py")
    decks = os.path.join(ROOT, "decks")
    os.makedirs(decks, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="decks-")
    try:
        entries = []
        for w in ws:
            e = {k: v for k, v in w.items() if k not in ("s", "slug", "n", "of", "min", "tags_list", "alone", "sizes", "mats")}
            e["out"] = w["slug"] + ".pptx"
            entries.append(e)
        data = os.path.join(tmp, "all.json")
        json.dump(entries, open(data, "w"), ensure_ascii=False)
        subprocess.run([sys.executable, gen, data, decks], check=True, stdout=subprocess.DEVNULL)
        pptxs = [os.path.join(decks, w["slug"] + ".pptx") for w in ws]
        for i in range(0, len(pptxs), 20):
            subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", decks] + pptxs[i:i + 20],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        from PIL import Image
        for w in ws:
            out = os.path.join(ROOT, "img", w["slug"])
            shutil.rmtree(out, ignore_errors=True)
            os.makedirs(out)
            pdf = os.path.join(decks, w["slug"] + ".pdf")
            subprocess.run(["pdftoppm", "-png", "-scale-to-x", "480", "-scale-to-y", "270", pdf,
                            os.path.join(tmp, "p")], check=True)
            pngs = sorted(glob.glob(os.path.join(tmp, "p-*.png")), key=lambda p: int(re.sub(r"\D", "", p.rsplit("-", 1)[1])))
            for k, p in enumerate(pngs, 1):
                Image.open(p).convert("RGB").save(os.path.join(out, f"{k}.jpg"), quality=72, optimize=True)
                os.remove(p)
        print(f"decks: {len(ws)} pptx, pdf and slide images")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    series, ws, sylls = load()
    if "--decks" in sys.argv:
        only = next((a.split("=", 1)[1].split(",") for a in sys.argv if a.startswith("--only=")), None)
        build_decks([w for w in ws if not only or w["slug"] in only])
    keep_files = {w["slug"] for w in ws}
    for f in glob.glob(os.path.join(ROOT, "decks", "*")):
        if os.path.splitext(os.path.basename(f))[0] not in keep_files:
            os.remove(f)
    for d in glob.glob(os.path.join(ROOT, "img", "*")):
        if os.path.basename(d) not in keep_files:
            shutil.rmtree(d)
    keep = {w["slug"] for w in ws}
    for d in glob.glob(os.path.join(ROOT, "w", "*")):
        if os.path.basename(d) not in keep:
            shutil.rmtree(d)
    ws_by_name = {w["name"].lower(): w for w in ws}
    index_page(series, ws)
    for s in series:
        lst = s["workshops"]
        for i, w in enumerate(lst):
            workshop_page(w, lst[i - 1] if i else None, lst[i + 1] if i + 1 < len(lst) else None, ws_by_name)
    series_index(series)
    syllabus_pages(sylls, ws_by_name)
    my_class_page()
    data_files(ws)
    print(f"built {len(ws)} workshops in {sum(1 for s in series if s['workshops'])} series, {len(sylls)} syllabuses")


if __name__ == "__main__":
    main()
