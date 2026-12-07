"""Check mini deck entries before generating: required fields, fit on the slides, and wording rules.
Usage: python3 check.py file.json [more.json ...]   Exit code 1 if any ERROR."""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fit import lines, para_height_pt

REQ = ["out", "name", "series", "kicker", "goal", "makes", "facts", "time", "size", "mode", "materials",
       "tags", "prep", "total", "steps", "teach", "learn", "made_by", "first_run", "cover_notes"]
STEP_REQ = ["type", "short", "title", "body", "time", "who", "notes"]
VAGUE = re.compile(r"\b(it|its|it's)\b", re.I)          # never in a title, label, short or value
NAME_VAGUE = re.compile(r"\b(it|its|it's|them|they|this|that|these|those)\b", re.I)  # never in a workshop name
VAGUE_END = re.compile(r"\b(this|that|these|those|them)[.?!]*$", re.I)
TIME = re.compile(r"^\d{1,3}:\d\d$")            # m:ss
TIME_ANY = re.compile(r"^(\d{1,3}:\d\d|\d{1,2}:\d\d:\d\d|Day \d)$")  # also h:mm:ss or Day N
BAD = [("—", "use the en-dash –"), ("--", "use the en-dash –"), ("@", "no email addresses"),
       ("password", "no passwords"), ("passcode", "no passwords")]

def secs(t): m, s = t.split(":"); return int(m) * 60 + int(s)

def check(d):
    out = []
    E = lambda m: out.append("ERROR " + m)
    W = lambda m: out.append("warn  " + m)
    for k in REQ:
        if k not in d or d[k] in ("", [], None): E(f"missing {k}")
    if out: return out
    blob = json.dumps(d, ensure_ascii=False)
    for bad, why in BAD:
        if bad.lower() in blob.lower(): E(f"contains '{bad}': {why}")
    # labels that must name their subject
    labels = [("name", d["name"]), ("kicker", d["kicker"]), ("time", d["time"]), ("size", d["size"]),
              ("mode", d["mode"])] + [(f"step{i}.title", s["title"]) for i, s in enumerate(d["steps"], 1)] \
             + [(f"step{i}.short", s["short"]) for i, s in enumerate(d["steps"], 1)] \
             + [(f"step{i}.who", s["who"]) for i, s in enumerate(d["steps"], 1)]
    for where, t in labels:
        if VAGUE.search(t): E(f"{where} uses 'it' without naming the thing: {t!r}")
        if VAGUE_END.search(t): E(f"{where} ends on a vague word: {t!r}")
    if NAME_VAGUE.search(d["name"]): E(f"name leans on a pronoun; name the thing: {d['name']!r}")
    # Library tile text: "You'll make" line, and the carousel hook for featured workshops
    if VAGUE.search(d["makes"]) or VAGUE_END.search(d["makes"]): E(f"makes leans on a pronoun; name the thing: {d['makes']!r}")
    if len(d["makes"]) > 90: E(f"makes is {len(d['makes'])} characters; keep the line under 90 for the library tile")
    if d["makes"].endswith("."): W("makes is a phrase, not a sentence: drop the final period")
    if d.get("featured") and not d.get("hook"): E("featured needs a hook for the carousel")
    if d.get("hook"):
        if VAGUE.search(d["hook"]): E(f"hook uses 'it' without naming the thing: {d['hook']!r}")
        if len(d["hook"]) > 90: E(f"hook is {len(d['hook'])} characters; keep the carousel line under 90")
    # body text: flag a bullet that starts or ends on 'it'
    bodies = [("prep", d["prep"]), ("teach", d["teach"]), ("learn", d["learn"])] + \
             [(f"step{i}.body", s.get("body", [])) for i, s in enumerate(d["steps"], 1)]
    for where, items in bodies:
        for x in items:
            if re.match(r"^(It|Its|It's)\b", x) or re.search(r"\b(it|them)[.?!]*$", x):
                W(f"{where} bullet leans on a pronoun, name the thing: {x!r}")
    # fit
    if lines(d["name"], 48, 8.6, "head") > 2: E("name takes 3+ lines on the cover; shorten")
    if lines(d["goal"], 22, 8.2) > 2: E(f"goal takes {lines(d['goal'],22,8.2)} lines on the cover (max 2)")
    if lines(d["kicker"], 14, 8.6) > 1: E("kicker wraps")
    if lines(d["facts"], 16, 8.6) > 1: E("facts line wraps")
    for k in ("time", "size", "mode"):
        if lines(d[k], 17, 2.25, "head") > 2: E(f"{k} value too long for its card: {d[k]!r}")
    if lines(d["materials"], 18, 8.4) > 2: E("materials take 3+ lines (max 2)")
    if lines(d["tags"], 16, 8.0) > 1: E("tags wrap")
    if para_height_pt(d["prep"], 18, 5.3, 10) > 245: E("prep list too long for its slide")
    n = len(d["steps"])
    if n > 8: E(f"{n} steps; max 8 per deck")
    rs = 16 if n <= 6 else 13
    for i, s in enumerate(d["steps"], 1):
        for k in STEP_REQ:
            if k not in s or s[k] in ("", [], None):
                if not (k == "body" and s.get("grid")): E(f"step{i} missing {k}")
        if s.get("type") not in ("talk", "you", "share"): E(f"step{i} type must be talk, you or share")
        if not TIME_ANY.match(s.get("time", "")): E(f"step{i} time must be m:ss (or h:mm:ss, or Day N), got {s.get('time')!r}")
        if lines(s["short"], rs, 1.65) > 1: E(f"step{i} short label wraps in the run of show: {s['short']!r}")
        if s.get("grid"): continue
        tl = lines(s["title"], 34, 6.7, "head")
        if tl > 2: E(f"step{i} title takes {tl} lines (max 2): {s['title']!r}")
        by = 1.8 if tl == 1 else 2.35
        bs = 20 if len(s["body"]) <= 4 else 18
        h = para_height_pt(s["body"], bs, 6.7, 8 if bs == 20 else 6)
        if h > (5.0 - by - 0.15) * 72: E(f"step{i} body too long for the slide ({int(h)}pt > {int((5.0-by-0.15)*72)}pt)")
        if lines(s["who"], 16, 2.25) > 1: E(f"step{i} who wraps: {s['who']!r}")
    if all(TIME.match(s.get("time", "")) for s in d["steps"]) and TIME.match(d["total"]):
        tot = sum(secs(s["time"]) for s in d["steps"])
        if tot != secs(d["total"]): E(f"total {d['total']} != sum of steps {tot//60}:{tot%60:02d}")
    for k in ("teach", "learn"):
        if para_height_pt(d[k], 16, 3.7, 8) > 2.6 * 72: E(f"{k} box overflows")
    if "seq" not in d and "part_of" not in d: E("needs seq, or part_of for a workshop outside a series")
    cred = para_height_pt([d["first_run"], "Free to use and adapt for non-commercial teaching, with credit, under CC BY-NC-SA 4.0.",
                           d.get("part_of") or f"Part of {d['series']}: {d.get('seq','')}."], 20, 8.4, 14)
    if cred > 2.45 * 72: E("credits text overflows; shorten first_run")
    return out

bad = False
for path in sys.argv[1:]:
    for d in json.load(open(path)):
        res = check(d)
        if res:
            print(f"{d.get('name','?')}:")
            for r in res: print("  " + r)
            bad = bad or any(r.startswith("ERROR") for r in res)
print("FAIL" if bad else "OK")
sys.exit(1 if bad else 0)
