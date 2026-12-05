"""Rough text-fit estimates for the mini deck layout (Montserrat Bold heads, Lato body).
Widths are approximate advance widths in em. They lean wide on purpose, so a line that
passes here should fit in Google Slides too."""
import re

MB = {" ": .27, "i": .29, "l": .29, "j": .3, "f": .39, "t": .41, "r": .41, ".": .27, ",": .27,
      ":": .27, ";": .27, "'": .24, "!": .3, "|": .3, "(": .38, ")": .38, "?": .54, "-": .4,
      "–": .62, "m": .99, "w": .87, "M": .92, "W": 1.04, "I": .31, "J": .55, "&": .75, "+": .62}
LR = {" ": .26, "i": .24, "l": .24, "j": .25, "f": .32, "t": .34, "r": .35, ".": .25, ",": .25,
      ":": .25, ";": .25, "'": .2, "!": .3, "|": .3, "(": .32, ")": .32, "?": .47, "-": .35,
      "–": .55, "m": .84, "w": .76, "M": .86, "W": 1.0, "I": .3, "J": .4, "&": .7, "+": .58}

def em(s, font):
    t = MB if font == "head" else LR
    lower, upper = (.62, .73) if font == "head" else (.52, .64)
    w = 0
    for ch in s:
        if ch in t: w += t[ch]
        elif ch.isdigit(): w += .63 if font == "head" else .58
        elif ch.isupper(): w += upper
        else: w += lower
    return w

def lines(s, size_pt, width_in, font="body"):
    """Greedy word wrap; returns the number of lines the text takes."""
    cap = width_in * 72 / size_pt * 0.95  # 5% safety margin
    n, cur = 1, 0.0
    for word in s.split(" "):
        w = em(word, font); sp = em(" ", font)
        if cur == 0: cur = w
        elif cur + sp + w <= cap: cur += sp + w
        else: n += 1; cur = w
    return n

def para_height_pt(items, size_pt, width_in, after_pt, font="body"):
    return sum(lines(x, size_pt, width_in, font) * size_pt * 1.2 + after_pt for x in items)
