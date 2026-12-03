"""slides/check_deck.py -- layout and style audit for slides/deck.html.

Run from the repository root after any deck edit::

    python slides/check_deck.py

It renders the deck with weasyprint and fails (exit 1) on any of:

* a page count that differs from the number of ``<section class="slide">``,
  which is what happens when a slide's content does not fit the page;
* a box that falls outside the 338.7mm x 190.5mm page;
* two text lines on the same page whose rectangles overlap, which is how a
  label collision shows up when nobody can look at the rendered image;
* text that runs past the footer rule;
* non-ASCII characters other than the Vietnamese names and the typographic
  minus and multiplication signs, since the source is meant to stay on a US
  keyboard and math is written as TeX.

The deck's type scale (24pt body, 18pt subtext) is fixed in slides.css; this
script does not check font sizes, only that the result fits. It renders the
same typeset document as build_deck.py, so inline math is measured too.
"""

from __future__ import annotations

import sys
from pathlib import Path

from weasyprint import HTML

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "slides"))
from build_deck import typeset  # the slides directory is on the path above

DECK = ROOT / "slides" / "deck.html"

PAGE_W, PAGE_H = 338.7, 190.5      # mm, from @page in slides.css
FOOTER_TOP = PAGE_H - 11.0         # footer block starts about here
MM = 96 / 25.4                     # px per mm on weasyprint's 96dpi canvas

# Characters allowed outside ASCII: the two authors' names, plus the typographic
# signs the deck uses instead of bare keyboard substitutes (true minus and
# multiplication sign).
NAMES = {"Trần", "Văn", "Tấn", "Khôi", "Lê", "Thành", "Đạt"}
ALLOWED = set("".join(NAMES)) | {"−", "×"}


def walk(box):
    yield box
    for child in getattr(box, "children", ()) or ():
        yield from walk(child)


def rect_mm(box):
    try:
        x, y = box.position_x, box.position_y
        return (x / MM, y / MM, (x + box.margin_width()) / MM, (y + box.margin_height()) / MM)
    except Exception:
        return None


def line_text(box) -> str:
    parts = []
    for d in walk(box):
        if d.__class__.__name__ == "TextBox" and getattr(d, "text", None):
            parts.append(d.text)
    return " ".join(" ".join(parts).split())


def is_footer(box) -> bool:
    el = getattr(box, "element", None)
    if el is not None and hasattr(el, "get"):
        if any(k in (el.get("class") or "") for k in ("foot", "owner", "pg")):
            return True
    node = getattr(box, "parent", None)
    while node is not None:
        el = getattr(node, "element", None)
        if el is not None and hasattr(el, "get"):
            if any(k in (el.get("class") or "") for k in ("foot", "owner", "pg")):
                return True
        node = getattr(node, "parent", None)
    return False


def contained(a, b) -> bool:
    return (a[0] - 0.3 <= b[0] and a[1] - 0.3 <= b[1]
            and a[2] + 0.3 >= b[2] and a[3] + 0.3 >= b[3])


def overlap_area(a, b) -> float:
    dx = min(a[2], b[2]) - max(a[0], b[0])
    dy = min(a[3], b[3]) - max(a[1], b[1])
    return dx * dy if dx > 0 and dy > 0 else 0.0


def main() -> int:
    source = DECK.read_text(encoding="utf-8")
    doc = HTML(string=typeset(source), base_url=str(DECK.parent)).render()
    sections = source.count('<section class="slide')
    problems = 0

    print(f"pages {len(doc.pages)} / sections {sections}")
    if len(doc.pages) != sections:
        print("  FAIL page count differs: a slide is too tall for the page")
        problems += 1

    for i, page in enumerate(doc.pages, 1):
        boxes = list(walk(page._page_box))
        for b in boxes:
            r = rect_mm(b)
            if r is None or r[2] - r[0] < 0.5:
                continue
            if b.__class__.__name__ == "PageBox" or b.element_tag == "html":
                continue
            if r[0] < -0.6 or r[1] < -0.6 or r[2] > PAGE_W + 0.6 or r[3] > PAGE_H + 0.6:
                print(f"  p{i} FAIL outside the page: {b.element_tag} {r}")
                problems += 1

        lines = [b for b in boxes
                 if b.__class__.__name__ == "LineBox" and not is_footer(b)]
        for j, a in enumerate(lines):
            ra = rect_mm(a)
            if ra is None:
                continue
            if ra[3] > FOOTER_TOP:
                print(f"  p{i} FAIL text runs into the footer: {line_text(a)[:44]!r}")
                problems += 1
            for b in lines[j + 1:]:
                rb = rect_mm(b)
                if rb is None:
                    continue
                ta, tb = line_text(a), line_text(b)
                if ta == tb or contained(ra, rb) or contained(rb, ra):
                    continue        # the same text nested in a pill or a cell
                area = overlap_area(ra, rb)
                if area > 0.8:
                    print(f"  p{i} FAIL overlapping text: {ta[:30]!r} and {tb[:30]!r}")
                    problems += 1

    odd = {}
    for ch in source:
        if ord(ch) > 127:
            odd[ch] = odd.get(ch, 0) + 1
    if odd:
        described = ", ".join(f"U+{ord(c):04X} {c!r} x{n}" for c, n in sorted(odd.items()))
        print(f"  note non-ASCII present: {described}")
        stray = {c: n for c, n in odd.items() if c not in ALLOWED}
        if stray:
            print("  FAIL unexplained non-ASCII: "
                  + ", ".join(f"U+{ord(c):04X} {c!r}" for c in stray))
            problems += 1

    print("OK" if problems == 0 else f"{problems} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
