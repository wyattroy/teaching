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
           "%3Cpath d='M16 16V2a14 14 0 0 1 14 14z' fill='%23FFD23F'/%3E%3Cpath d='M16 16h14a14 14 0 0 1-14 14z' fill='%233EC6A8'/%3E"
           "%3Cpath d='M16 16v14A14 14 0 0 1 2 16z' fill='%235B8CFF'/%3E%3Cpath d='M16 16H2A14 14 0 0 1 16 2z' fill='%23FF5FA2'/%3E%3C/svg%3E")

# Tiles are colored by the workshop's feel: each feel is a hue family and each tile takes the next shade.
FEELS = {
    "fun": ("Fun", [350, 22, 44, 330, 8, 52, 30, 340], "#FFE14D"),
    "playful + creative": ("Playful + creative", [96, 150, 170, 80, 130], "#FFD23F"),
    "theoretical": ("Theoretical", [266, 290, 250], "#7CF2C9"),
    "serious": ("Serious", [206, 222, 190, 238, 214, 198], "#FFB547"),
}
FALLBACK_FEEL = "playful + creative"  # a workshop tagged only five-minute or standalone


def colorize(ws):
    seen = {}
    for w in ws:
        feel = next((t for t in w["tags_list"] if t in FEELS), FALLBACK_FEEL)
        label, hues, pop = FEELS[feel]
        i = seen[feel] = seen.get(feel, -1) + 1
        h = hues[i % len(hues)]
        yellow = 40 < h < 70
        w["feel"], w["feel_label"] = feel, label
        w["bg"] = f"hsl({h} 92% {70 if yellow else 77}%)"
        w["style"] = (f"--bg:{w['bg']};--soft:hsl({h} 90% 93%);--deep:hsl({h} 78% 38%);"
                      f"--pop:{'#FF5FA2' if yellow else pop}")


def art(w):
    path = os.path.join(CONTENT, "art", w["slug"] + ".svg")
    if not os.path.exists(path):
        sys.exit(f"{w['slug']}: no illustration at content/art/{w['slug']}.svg")
    svg = open(path).read().strip()
    return svg.replace(' xmlns="http://www.w3.org/2000/svg"', ' aria-hidden="true" focusable="false"', 1)


SHARE_IMG = "https://wyattroy.github.io/teaching/assets/share-card.png"
SHARE_ALT = "Workshop Library: 97 free design workshops, with colorful icons from the workshops."


def page(title, body, root, desc="", here=""):
    def nav(href, label, key, cls=""):
        cur = ' aria-current="page"' if key == here else ""
        c = f' class="{cls}"' if cls else ""
        return f'<a href="{root}{href}"{c}{cur}>{label}</a>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Workshop Library">
<meta property="og:image" content="{SHARE_IMG}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{SHARE_ALT}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{SHARE_IMG}">
<link rel="icon" href="{FAVICON}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700;800&display=swap">
<link rel="stylesheet" href="{root}assets/style.css">
<script>try{{document.documentElement.dataset.mode=localStorage.getItem("wr-teaching-mode")==="learn"?"learn":"teach"}}catch(e){{document.documentElement.dataset.mode="teach"}}</script>
</head>
<body data-root="{root}">
<a class="skip" href="#main">Skip to content</a>
<header class="site">
  <div class="wrap bar">
    <a class="brand" href="{root}"><span class="mark" aria-hidden="true"></span>Workshop Library</a>
    <div class="mode" role="group" aria-label="I want to">
      <span class="mode-label">I want to</span>
      <div class="switch"><button type="button" data-mode-btn="teach">Teach</button><button type="button" data-mode-btn="learn">Learn</button></div>
    </div>
    <nav class="nav" aria-label="Site">
      {nav("series/", "Series", "series", "nl")}
      {nav("syllabuses/", "Syllabuses", "syllabuses", "nl")}
      {nav("my-class/", 'My class <span class="count" data-class-count hidden></span>', "my-class", "bag")}
    </nav>
    <details class="menu"><summary aria-label="Menu"><span aria-hidden="true"></span></summary>
        <div class="menu-list">{nav("", "All workshops", "home")}{nav("series/", "Series", "series")}{nav("syllabuses/", "Syllabuses", "syllabuses")}</div></details>
  </div>
</header>
<main id="main">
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


def position(w, short=False):
    if w["s"]["slug"] == "standalone":
        return "Standalone" if short else "Standalone workshop"
    of = f" of {w['of']}" if w["of"] and not short else ""
    return f"Workshop {w['n']}{of}"


def time_key(m):
    """Library time filter: under 15 min, 15–30 min, or longer (including multi-day)."""
    if m is None or m > 30:
        return "long"
    return "short" if m < 15 else "mid"


TIME_LABEL = [("short", "Under 15 min"), ("mid", "15–30 min"), ("long", "Over 30 min")]


def tile(w, root, i, numbered=False):
    """A workshop as a product tile: colored art, badges, quick add, and a hover panel with the goal."""
    s = w["s"]
    attrs = {
        "data-slug": w["slug"], "data-i": i, "data-series": s["slug"], "data-time": time_key(w["min"]),
        "data-size": " ".join(w["sizes"]), "data-alone": "1" if w["alone"] else "0",
        "data-mat": " ".join(w["mats"]), "data-tag": " ".join(slugify(t) for t in w["tags_list"]),
        "data-min": w["min"] if w["min"] is not None else 100000, "data-name": w["name"].lower(),
    }
    a = " ".join(f'{k}="{esc(v)}"' for k, v in attrs.items())
    href = f"{root}w/{esc(w['slug'])}/"
    badges = []
    if numbered and s["slug"] != "standalone":
        badges.append(f'<span class="badge num">{w["n"]}</span>')
    if "five-minute" in w["tags_list"]:
        badges.append('<span class="badge">5-minute</span>')
    if w.get("featured"):
        badges.append('<span class="badge">Featured</span>')
    if w["alone"]:
        badges.append('<span class="badge dark learn-only">Works alone</span>')
    return f"""<article class="tile" style="{w['style']}" {a}>
  <button type="button" class="quick" data-add="{esc(w['slug'])}" aria-pressed="false"><span class="plus" aria-hidden="true">+</span><span class="sr add-off">Add {esc(w['name'])} to my class</span><span class="sr add-on">Remove {esc(w['name'])} from my class</span></button>
  <a class="cover" href="{href}" tabindex="-1" aria-hidden="true">
    <span class="badges">{''.join(badges)}</span>
    <span class="art">{art(w)}</span>
    <span class="peek"><span class="goal">{esc(w['goal'])}</span><span class="make"><b>You'll make</b>{esc(w['makes'])}</span></span>
  </a>
  <div class="info">
    <p class="kicker"><a href="{root}series/{esc(s['slug'])}/">{esc(s['name'])}</a> · {position(w, True)}</p>
    <h3><a href="{href}">{esc(w['name'])}</a></h3>
    <p class="meta"><span class="dot" title="{esc(w['feel_label'])}"></span><span class="sr">{esc(w['feel_label'])}.</span>{esc(w['time'])} · {esc(w['size'])}</p>
  </div>
</article>"""


# ---------- pages ----------

def options(name, opts, counts):
    return "".join(
        f'<label class="opt"><input type="checkbox" name="{name}" value="{esc(v)}"><span>{esc(label)}</span> <small>{counts.get(v, 0)}</small></label>'
        for v, label in opts if counts.get(v, 0))


def dropdown(name, label, opts, counts):
    return (f'<details class="dd" data-dd="{name}"><summary class="pill">{esc(label)} <span class="n" data-n hidden></span>'
            f'<span class="chev" aria-hidden="true"></span></summary><div class="dd-menu">{options(name, opts, counts)}</div></details>')


def slide(w, root, on):
    return f"""<div class="slide{' on' if on else ''}" data-slide style="{w['style']}">
  <div class="copy">
    <p class="eyebrow">{esc(w['s']['name'])} · {esc(w['time'])}</p>
    <h2>{esc(w['name'])}</h2>
    <p class="hook">{esc(w['hook'])}</p>
    <a class="btn" href="{root}w/{esc(w['slug'])}/"><span class="teach-only">See the run sheet</span><span class="learn-only">Try this workshop alone</span> <span aria-hidden="true">→</span></a>
  </div>
  <div class="art">{art(w)}</div>
</div>"""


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
    n = len(ws)
    featured = [w for w in ws if w.get("featured")] or ws[:1]
    if not featured[0].get("hook"):
        featured[0]["hook"] = featured[0]["goal"]
    slides = "".join(slide(w, root, k == 0) for k, w in enumerate(featured))
    drawer = "".join(
        f'<fieldset><legend>{esc(legend)}</legend>{options(name, opts, counts)}</fieldset>' for name, legend, opts, counts in [
            ("tag", "Qualities", [(slugify(t), t) for t in tags], count(lambda w: [slugify(t) for t in w["tags_list"]])),
            ("alone", "Solo or group", [("1", "Works alone"), ("0", "Needs other people")], count(lambda w: ["1" if w["alone"] else "0"])),
            ("mat", "Materials", list(MAT_LABEL.items()), count(lambda w: w["mats"])),
        ])
    legend = "".join(f'<span><i style="background:hsl({FEELS[k][1][0]} 92% 77%)"></i>{esc(FEELS[k][0])}</span>' for k in FEELS)
    body = f"""<h1 class="sr">Workshop Library</h1>
<section class="wrap hero" aria-label="Featured workshops">
  <div class="car" data-carousel style="--slide-bg:{featured[0]['bg']}">
    <p class="tagline"><b>{n} free workshops.</b> I created these to teach creativity and design! Tweak them, copy them, do them!</p>
    {slides}
    <div class="car-ctl" data-car-ctl hidden><div class="dots" data-dots></div>
      <button type="button" class="arrow" data-prev aria-label="Previous featured workshop">‹</button>
      <button type="button" class="arrow" data-next aria-label="Next featured workshop">›</button></div>
  </div>
</section>
<div class="wrap library" id="library">
  <form class="filter-form" role="search" onsubmit="return false">
    <div class="frow">
      <label class="search"><span class="sr">Search workshops</span>
        <input type="search" name="q" placeholder="Search workshops" autocomplete="off"></label>
      <div class="pills">
      {dropdown("time", "Time", TIME_LABEL, count(lambda w: [time_key(w["min"])]))}
      {dropdown("size", "Group size", [("any", "Any size"), ("pairs", "Pairs"), ("small", "Small groups"), ("whole", "Whole class")], count(lambda w: w["sizes"]))}
      {dropdown("series", "Topic", [(s["slug"], s["name"]) for s in series if s["workshops"]], count(lambda w: [w["s"]["slug"]]))}
      <button type="button" class="pill" data-open-drawer aria-controls="more-filters">More filters <span class="n" data-more-n hidden></span></button>
      </div>
      <div class="tally"><p class="result-count" aria-live="polite"><span data-shown>{n}</span> of {n} workshops</p>
      <label class="sort"><span class="sr">Sort workshops</span><select name="sort" class="pill">
        <option value="">Sort: Course order</option><option value="short">Sort: Shortest first</option><option value="az">Sort: A to Z</option></select></label></div>
    </div>
    <div class="active" data-active></div>
    <aside class="drawer" id="more-filters" aria-label="More filters" data-drawer>
      <button type="button" class="close" data-close-drawer aria-label="Close filters">✕</button>
      <h2>More filters</h2>
      {drawer}
      <p class="feel-key">Tile colors show the feel: {legend}</p>
      <div class="foot"><button type="button" class="btn" data-close-drawer>Show <span data-shown>{n}</span> workshops</button>
        <button type="button" class="btn ghost" data-clear>Clear all</button></div>
    </aside>
  </form>
  <div class="scrim" data-close-drawer></div>
  <p class="mode-note learn-only">Workshops you can do alone come first. Each page opens on how to try the workshop on your own.</p>
  <div class="grid" data-grid>
{chr(10).join(tile(w, root, i) for i, w in enumerate(ws))}
  </div>
  <p class="empty" data-empty hidden>No workshop matches all of these. <button type="button" class="btn ghost" data-clear>Clear filters</button></p>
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
    pos = position(w)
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
    notes = "".join(f"<li><b>{esc(st['title'])}{'' if st['title'][-1:] in '.?!' else '.'}</b> {esc(st['notes'])}</li>" for st in w["steps"])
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
    body = f"""<article class="workshop" data-workshop="{esc(w['slug'])}" style="{w['style']}">
<header class="w-hero">
  <div class="wrap w-hero-in">
    <div class="w-copy">
      <p class="kicker"><a href="../../series/{esc(s['slug'])}/">{esc(s['name'])}</a> · {pos}</p>
      <h1>{esc(w['name'])}</h1>
      <p class="lede">{esc(w['goal'])}</p>
      <p class="make-box"><b>You'll make</b>{esc(w['makes'])}</p>
      <div class="actions">{add_button(w)}{''.join(dl)}</div>
    </div>
    <div class="w-art">{art(w)}</div>
  </div>
</header>
<div class="wrap w-body">
<dl class="facts-grid">
  <div><dt>Time</dt><dd>{esc(w['time'])}</dd></div>
  <div><dt>Group size</dt><dd>{esc(w['size'])}</dd></div>
  <div><dt>Format</dt><dd>{esc(w['mode'])}{'' if w['alone'] else ' <span class="needs">Needs other people</span>'}</dd></div>
  <div><dt>Feel</dt><dd><ul class="tags">{tag_links(w, root)}</ul></dd></div>
  <div class="wide"><dt>Materials</dt><dd>{esc(w['materials'])}</dd></div>
</dl>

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
</div>
</article>"""
    write(f"w/{w['slug']}/index.html", page(f"{w['name']} | Workshop Library", body, root, w["goal"]))


def series_index(series):
    root = "../"
    items = ""
    for s in series:
        if not s["workshops"]:
            continue
        mins = [w["min"] for w in s["workshops"] if w["min"] is not None]
        thumbs = "".join(f'<span class="thumb" style="{w["style"]}">{art(w)}</span>' for w in s["workshops"][:4])
        items += f"""<li class="series-card">
  <a class="thumbs" href="{esc(s['slug'])}/" tabindex="-1" aria-hidden="true">{thumbs}</a>
  <h2><a href="{esc(s['slug'])}/">{esc(s['name'])}</a></h2>
  <p class="where">{esc(s['where'])}</p>
  <p>{esc(s['desc'])}</p>
  <p class="facts"><span>{len(s['workshops'])} workshops</span><span>{fmt_minutes(sum(mins))} in all</span></p>
</li>"""
    body = f"""<div class="wrap page"><section class="page-head"><h1>Series</h1>
<p class="lede">Workshops grouped by the course or event they came from, in the order they ran.</p></section>
<ul class="series-list">{items}</ul></div>"""
    write("series/index.html", page("Series | Workshop Library", body, root, "Workshops grouped by course.", "series"))
    for s in series:
        if not s["workshops"]:
            continue
        root = "../../"
        ordered = s["slug"] != "standalone"
        tiles = "\n".join(tile(w, root, i, numbered=ordered) for i, w in enumerate(s["workshops"]))
        note = ("<p class='small'>Numbers follow the original course order. Gaps are sessions that ran without slides, "
                "or ideas that never ran.</p>") if ordered else ""
        body = f"""<div class="wrap page"><section class="page-head"><p class="kicker"><a href="../">Series</a></p>
<h1>{esc(s['name'])}</h1><p class="where">{esc(s['where'])}</p><p class="lede">{esc(s['desc'])}</p>
<div class="actions"><button type="button" class="btn" data-add-all="{esc(' '.join(w['slug'] for w in s['workshops']))}">Add all {len(s['workshops'])} to my class</button></div></section>
<div class="grid">{tiles}</div>{note}</div>"""
        write(f"series/{s['slug']}/index.html", page(f"{s['name']} | Workshop Library", body, root, s["desc"], "series"))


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
    body = f"""<div class="wrap page"><section class="page-head"><h1>Syllabuses</h1>
<p class="lede">Full courses I've built from workshops like these. These are proposals I haven't taught yet.</p></section>
<ul class="series-list">{items}</ul></div>"""
    write("syllabuses/index.html", page("Syllabuses | Workshop Library", body, "../", "Course proposals.", "syllabuses"))
    root = "../../"
    for y in sylls:
        weeks = ""
        for wk in y["weeks"]:
            parts = []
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
        body = f"""<article class="wrap page syllabus">
<section class="page-head"><p class="kicker"><a href="../">Syllabuses</a> · <span class="badge">{esc(y['status'])}</span></p>
<h1>{esc(y['name'])}</h1><p class="where">{esc(y['subtitle'])}</p><p class="meta">{esc(y['meta'])}</p></section>
<section class="premise">{premise}</section>
{extra}
<section><h2>Week by week</h2><ol class="weeks">{weeks}</ol></section>
{extra_g}
<p class="small">A course proposal by <a href="{AUTHOR_URL}">Wyatt Roy</a>, shared under <a href="{LICENSE_URL}" rel="license">{LICENSE_NAME}</a>.</p>
</article>"""
        write(f"syllabuses/{y['slug']}/index.html",
              page(f"{y['name']} | Workshop Library", body, root, f"{y['name']}: {y['subtitle']}. A course proposal.", "syllabuses"))


def my_class_page():
    body = """<div class="wrap page"><section class="page-head"><h1>My class</h1>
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
</div></div>"""
    write("my-class/index.html", page("My class | Workshop Library", body, "../",
                                      "Build a class from workshops in the library.", "my-class"))


def data_files(ws):
    out = []
    for w in ws:
        out.append({
            "slug": w["slug"], "name": w["name"], "series": w["s"]["name"], "seriesSlug": w["s"]["slug"],
            "n": w["n"], "of": w["of"], "goal": w["goal"], "makes": w["makes"], "feel": w["feel"], "color": w["bg"],
            "time": w["time"], "minutes": w["min"],
            "size": w["size"], "mode": w["mode"], "alone": w["alone"], "materials": w["materials"],
            "tags": w["tags_list"],
            "steps": [{"type": s["type"], "title": s["title"], "time": s["time"], "who": s["who"]} for s in w["steps"]],
            "pptx": f"decks/{w['slug']}.pptx" if os.path.exists(os.path.join(ROOT, "decks", w["slug"] + ".pptx")) else None,
            "pdf": f"decks/{w['slug']}.pdf" if os.path.exists(os.path.join(ROOT, "decks", w["slug"] + ".pdf")) else None,
        })
    write("data/workshops.json", json.dumps(out, ensure_ascii=False, indent=1))
    search = {}
    for w in ws:
        bits = [w["name"], w["goal"], w["makes"], w["materials"], w["s"]["name"], w["tags"], w["cover_notes"], w["mode"], w["size"]]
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
            e = {k: v for k, v in w.items() if k not in ("s", "slug", "n", "of", "min", "tags_list", "alone", "sizes", "mats",
                                                         "feel", "feel_label", "bg", "style")}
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
    colorize(ws)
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
