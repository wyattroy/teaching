# Workshop Library

Hands-on design workshops by [Wyatt Roy](https://wyattroy.com), each with a short slide deck,
timings, a facilitator script and a way to try the workshop on your own. A static site: plain HTML,
CSS and a little JavaScript, no framework and no build server.

## What's where

| Path | What it is |
|---|---|
| `content/workshops/*.json` | **The source.** One entry per workshop, one file per series |
| `content/series.json` | Series names, order and descriptions |
| `content/syllabuses/*.json` | The course proposals on the Syllabuses page |
| `tools/decks/` | The deck generator (`gen.py`), its checker (`check.py`), text fitting (`fit.py`) and the writing guide (`GUIDE.md`) |
| `scripts/build.py` | Builds every page from `content/` |
| `assets/` | Stylesheet and script |
| `index.html`, `w/`, `series/`, `syllabuses/`, `my-class/`, `data/` | Built pages and data |
| `decks/`, `img/` | Built slides (.pptx and PDF) and slide previews |

## Change a workshop

1. Edit its entry in `content/workshops/`. `tools/decks/GUIDE.md` explains every field.
2. Check it: `python3 tools/decks/check.py content/workshops/*.json`
3. Rebuild: `python3 scripts/build.py --decks` (or without `--decks` if only page text changed)
4. Commit the content and the rebuilt files together.

`--decks` needs `python-pptx`, `Pillow`, LibreOffice and `pdftoppm`, and the Montserrat Bold and
Lato fonts installed so the PDFs match Google Slides. The pages alone need only Python 3.

## Publish

Turn on GitHub Pages for this repository (Settings, Pages, deploy from the `main` branch, root folder).
Every link is relative, so the site works at any address, such as `wyattroy.com/teaching/`.

## License

Workshops, slides and text: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
See `LICENSE.md`.
