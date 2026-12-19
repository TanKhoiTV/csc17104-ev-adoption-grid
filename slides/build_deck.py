"""slides/build_deck.py -- typeset the deck and write slides.pdf.

``slides/deck.html`` keeps mathematics as TeX between dollar signs, so the
source stays readable and on a US keyboard. WeasyPrint cannot run MathJax and
does not implement MathML, so this script typesets every expression with
matplotlib's mathtext -- the same renderer ``figures.py`` uses for the charts --
and inlines the result as an SVG.

Each SVG is sized in ``em`` and carries the expression's depth as a negative
``vertical-align``, so one rendering follows whatever type size it lands in
(body, 20pt table, 18pt appendix) and sits on the text baseline.

Run from the repository root::

    python slides/build_deck.py
"""

from __future__ import annotations

import base64
import io
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import mathtext
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from weasyprint import HTML

ROOT = Path(__file__).resolve().parent.parent
DECK = ROOT / "slides" / "deck.html"
PDF = ROOT / "slides.pdf"

BASE_PT = 100.0                 # render large, scale down with em: exact metrics
INK, MUTED, ACCENT = "#1a1a1a", "#46555f", "#0b3d5c"

MATH = re.compile(r"\$([^$\n]+)\$")
TAG = re.compile(r"<\s*(/?)\s*([a-zA-Z][a-zA-Z0-9]*)([^>]*)>")
VOID = {"br", "img", "meta", "link", "hr", "input"}


def _configure() -> None:
    """Use the body face for math, not a second font family.

    The deck is set in Segoe UI; DejaVu (matplotlib's default) is visibly
    heavier and wider, so every expression would read as a different voice.
    """
    matplotlib.rcParams.update({
        "mathtext.fontset": "custom",
        "mathtext.rm": "Segoe UI",
        "mathtext.it": "Segoe UI:italic",
        "mathtext.bf": "Segoe UI:bold",
        "mathtext.sf": "Segoe UI",
        "mathtext.tt": "Consolas",
        "svg.fonttype": "path",
    })


def _svg(tex: str, color: str) -> tuple[str, float, float]:
    """Return (data URI, height in em, depth in em) for one expression."""
    prop = FontProperties(size=BASE_PT)
    width, height, depth, _, _ = mathtext.MathTextParser("path").parse(
        tex, dpi=72, prop=prop)
    fig = Figure(figsize=(width / 72, height / 72), dpi=72)
    fig.patch.set_alpha(0)
    fig.text(0, depth / height, tex, fontproperties=prop, color=color,
             va="baseline")
    buffer = io.BytesIO()
    fig.savefig(buffer, format="svg", transparent=True)
    plt.close(fig)
    uri = base64.b64encode(buffer.getvalue()).decode("ascii")
    return uri, height / BASE_PT, depth / BASE_PT


def _math_image(tex: str, color: str, cache: dict) -> str:
    key = (tex, color)
    if key not in cache:
        cache[key] = _svg(tex, color)
    uri, height, depth = cache[key]
    alt = tex.strip("$").replace("\\mathrm", "").replace("{", "").replace("}", "")
    return (
        f'<img class="math" src="data:image/svg+xml;base64,{uri}" '
        f'style="height:{height:.4f}em;vertical-align:-{depth:.4f}em" '
        f'alt="{alt}">'
    )


def _colour(stack: list[tuple[str, str]]) -> str:
    """Math takes the colour of the block it sits in."""
    for tag, attrs in reversed(stack):
        if "title" in attrs:
            return "#ffffff"
        if tag == "th":
            return ACCENT
        if "muted" in attrs:
            return MUTED
    return INK


def typeset(source: str) -> str:
    """Replace every $expression$ with a baseline-aligned inline SVG."""
    _configure()
    cache: dict = {}
    pieces: list[str] = []
    stack: list[tuple[str, str]] = []

    for token in re.split(r"(<[^>]+>)", source):
        if token.startswith("<"):
            match = TAG.match(token)
            if match:
                closing, tag, attrs = match.groups()
                tag = tag.lower()
                if closing:
                    while stack and stack.pop()[0] != tag:
                        pass
                elif tag not in VOID:
                    stack.append((tag, attrs))
            pieces.append(token)
            continue

        colour = _colour(stack)
        pieces.append(MATH.sub(
            lambda m, colour=colour: _math_image("$" + m.group(1) + "$", colour, cache),
            token))

    return "".join(pieces)


def build(target: Path = PDF) -> Path:
    """Typeset deck.html and write the PDF."""
    html = typeset(DECK.read_text(encoding="utf-8"))
    HTML(string=html, base_url=str(DECK.parent)).write_pdf(target)
    return target


if __name__ == "__main__":
    print(f"wrote {build().relative_to(ROOT)}")
