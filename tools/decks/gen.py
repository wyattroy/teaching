import json, sys, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fit import lines

BG = "FAFAFA"; INK = "1B1B1F"; MUTED = "5F6368"; FOOT = "80868B"; CARD = "EEF0F3"
DARK = "1B1B1F"; ON_DARK = "E6E6E6"; ON_DARK_MUTED = "B8B8BD"; KICK_DARK = "F2896B"
TYPE = {"talk": ("I TALK", "2F5DA8"), "you": ("YOU DO", "D2401C"), "share": ("WE SHARE", "1B1B1F")}
HEAD = "Montserrat"; BODY = "Lato"

def rgb(h): return RGBColor.from_string(h)

def set_bg(slide, color):
    f = slide.background.fill; f.solid(); f.fore_color.rgb = rgb(color)

def text(slide, x, y, w, h, lines, size, color=INK, font=BODY, bold=False, align=None,
         bullets=False, space_after=0, anchor=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.1); tf.margin_top = tf.margin_bottom = Inches(0.05)
    if anchor: tf.vertical_anchor = anchor
    if isinstance(lines, str): lines = [lines]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run(); r.text = line
        f = r.font; f.size = Pt(size); f.bold = bold; f.name = font; f.color.rgb = rgb(color)
        if align: p.alignment = align
        if space_after: p.space_after = Pt(space_after)
        if bullets:
            pPr = p._p.get_or_add_pPr()
            pPr.set("marL", str(Emu(Inches(0.32)))); pPr.set("indent", str(-Emu(Inches(0.32))))
            buf = etree.SubElement(pPr, qn("a:buFont")); buf.set("typeface", "Arial")
            bu = etree.SubElement(pPr, qn("a:buChar")); bu.set("char", "•")
    return tb

def shape(slide, kind, x, y, w, h, fill, radius=None):
    s = slide.shapes.add_shape(kind, Inches(x), Inches(y), Inches(w), Inches(h))
    st = s._element.find(qn("p:style"))
    if st is not None: s._element.remove(st)
    s.fill.solid(); s.fill.fore_color.rgb = rgb(fill); s.line.fill.background()
    if radius is not None: s.adjustments[0] = radius
    return s

def footer(slide, d):
    text(slide, 0.5, 5.15, 9.0, 0.3, f"{d['name']}  |  {d['series']}  |  CC BY-NC-SA 4.0", 11, FOOT)

def notes(slide, t):
    if t: slide.notes_slide.notes_text_frame.text = t

def title(slide, t):
    text(slide, 0.5, 0.4, 9.0, 0.75, t, 32, INK, HEAD, True)

def build(d, out):
    prs = Presentation(); prs.slide_width = Inches(10); prs.slide_height = Inches(5.625)
    blank = prs.slide_layouts[6]
    new = lambda: prs.slides.add_slide(blank)

    # 1 cover
    s = new(); set_bg(s, DARK)
    text(s, 0.6, 0.7, 8.8, 0.4, d["kicker"], 14, KICK_DARK, BODY, True)
    one = lines(d["name"], 48, 8.6, "head") == 1
    text(s, 0.6, 1.3, 8.8, 0.95 if one else 1.75, d["name"], 48, "FFFFFF", HEAD, True)
    text(s, 0.6, 2.4 if one else 3.15, 8.4, 1.1, d["goal"], 22, ON_DARK)
    text(s, 0.6, 4.55, 8.8, 0.45, d["facts"], 16, ON_DARK_MUTED)
    notes(s, d.get("cover_notes"))

    # 2 at a glance
    s = new(); set_bg(s, BG); title(s, "Workshop at a glance")
    for i, (lab, val) in enumerate([("TIME", d["time"]), ("GROUP SIZE", d["size"]), ("SOLO OR GROUP", d["mode"])]):
        x = 0.5 + i * 3.075
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.35, 2.85, 1.3, CARD, 0.08)
        text(s, x + 0.2, 1.5, 2.45, 0.35, lab, 14, MUTED, BODY, True)
        vs = 24 if lines(val, 24, 2.25, "head") == 1 else 17
        text(s, x + 0.2, 1.88, 2.45, 0.7, val, vs, INK, HEAD, True)
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 0.5, 2.9, 9.0, 1.3, CARD, 0.08)
    text(s, 0.7, 3.05, 8.6, 0.35, "MATERIALS", 14, MUTED, BODY, True)
    text(s, 0.7, 3.42, 8.6, 0.7, d["materials"], 18, INK)
    text(s, 0.5, 4.42, 0.9, 0.4, "TAGS", 14, MUTED, BODY, True, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 1.3, 4.4, 8.2, 0.45, d["tags"], 16, INK, anchor=MSO_ANCHOR.MIDDLE)
    footer(s, d)

    # 3 before class
    s = new(); set_bg(s, BG); title(s, "Prep before class")
    text(s, 0.5, 1.35, 5.5, 3.5, d["prep"], 18, INK, bullets=True, space_after=10)
    shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 6.3, 1.35, 3.2, 3.5, CARD, 0.06)
    text(s, 6.5, 1.5, 2.8, 0.35, "RUN OF SHOW", 14, MUTED, BODY, True)
    steps = d["steps"]
    rs, ra = (16, 6) if len(steps) <= 6 else (13, 3)
    text(s, 6.5, 1.95, 1.85, 2.25, [st["short"] for st in steps], rs, INK, space_after=ra)
    text(s, 8.35, 1.95, 0.95, 2.25, [st["time"] for st in steps], rs, INK, align=PP_ALIGN.RIGHT, space_after=ra)
    text(s, 6.5, 4.25, 1.85, 0.45, "Total", 16, INK, BODY, True)
    text(s, 8.35, 4.25, 0.95, 0.45, d["total"], 16, INK, BODY, True, align=PP_ALIGN.RIGHT)
    footer(s, d)

    # steps
    n = len(steps)
    for i, st in enumerate(steps, 1):
        label, color = TYPE[st["type"]]
        s = new(); set_bg(s, BG)
        if st.get("grid"):
            g = st["grid"]
            text(s, 0.5, 0.45, 9.0, 0.4, f"STEP {i} OF {n}  ·  {label}  ·  {st['time']}", 14, color, BODY, True)
            text(s, 0.5, 0.85, 9.0, 0.75, st["title"], 32, INK, HEAD, True)
            for c, lab in enumerate(g["cols"]):
                text(s, 2.6 + c * 3.5, 1.75, 3.35, 0.4, lab, 16, MUTED, BODY, True, PP_ALIGN.CENTER)
            for r, lab in enumerate(g["rows"]):
                text(s, 0.5, 2.2 + r * 1.4, 1.95, 1.3, lab, 16, MUTED, BODY, True, PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
                for c in range(2):
                    cell = g["cells"][r][c]
                    hl = (r, c) == tuple(g["highlight"])
                    shp = shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, 2.6 + c * 3.5, 2.2 + r * 1.4, 3.35, 1.3,
                                "DCE6F5" if hl else CARD, 0.08)
                    text(s, 2.6 + c * 3.5, 2.2 + r * 1.4, 3.35, 1.3, cell, 20, color if hl else INK, HEAD, True,
                         PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        else:
            text(s, 0.5, 0.45, 6.9, 0.4, f"STEP {i} OF {n}  ·  {label}", 14, color, BODY, True)
            one = lines(st["title"], 34, 6.7, "head") == 1
            text(s, 0.5, 0.9, 6.9, 0.75 if one else 1.3, st["title"], 34, INK, HEAD, True)
            body = st["body"]; bs = 20 if len(body) <= 4 else 18
            by = 1.8 if one else 2.35
            text(s, 0.5, by, 6.9, 5.0 - by, body, bs, INK, bullets=True, space_after=8 if bs == 20 else 6)
            # Timer: an empty circle with the time in its own text box on top. A circle's text
            # area is only its inscribed square, so a 5-character time like 12:00 wraps inside it.
            shape(s, MSO_SHAPE.OVAL, 7.55, 1.2, 1.95, 1.95, color)
            text(s, 7.55, 1.2, 1.95, 1.95, st["time"], 30, "FFFFFF", HEAD, True, PP_ALIGN.CENTER,
                 anchor=MSO_ANCHOR.MIDDLE)
            text(s, 7.3, 3.3, 2.45, 0.45, st["who"], 16, INK, BODY, True, PP_ALIGN.CENTER)
        footer(s, d)
        notes(s, st.get("notes"))

    # make this workshop your own
    s = new(); set_bg(s, BG); title(s, "Make this workshop your own")
    for i, (lab, items) in enumerate([("TEACHING THIS WORKSHOP", d["teach"]), ("LEARNING ON YOUR OWN", d["learn"])]):
        x = 0.5 + i * 4.6
        shape(s, MSO_SHAPE.ROUNDED_RECTANGLE, x, 1.35, 4.4, 3.5, CARD, 0.06)
        text(s, x + 0.25, 1.55, 3.9, 0.35, lab, 14, MUTED, BODY, True)
        text(s, x + 0.25, 2.0, 3.9, 2.7, items, 16, INK, bullets=True, space_after=8)
    footer(s, d)

    # credits
    s = new(); set_bg(s, DARK)
    text(s, 0.6, 0.7, 8.8, 0.4, "CREDITS", 14, KICK_DARK, BODY, True)
    text(s, 0.6, 1.25, 8.8, 0.85, f"Made by {d['made_by']}", 36, "FFFFFF", HEAD, True)
    text(s, 0.6, 2.35, 8.6, 2.5, [d["first_run"],
         "Free to use and adapt for non-commercial teaching, with credit, under CC BY-NC-SA 4.0.",
         ] + ([d["part_of"]] if d.get("part_of") else [] if "part_of" in d else [f"Part of {d['series']}: {d['seq']}."]),
         20, ON_DARK, space_after=14)

    if d.get("howto"):
        s = new(); set_bg(s, BG); title(s, "How to use this template")
        text(s, 0.5, 1.35, 9.0, 3.6, d["howto"], 18, INK, bullets=True, space_after=10)
        footer(s, d)
    prs.save(out)

# Usage: python3 gen.py data.json [outdir]. A relative "out" path is written inside outdir.
data = json.load(open(sys.argv[1]))
outdir = sys.argv[2] if len(sys.argv) > 2 else "."
for d in data:
    out = d["out"] if os.path.isabs(d["out"]) else os.path.join(outdir, d["out"])
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    build(d, out)
    print("wrote", out)
