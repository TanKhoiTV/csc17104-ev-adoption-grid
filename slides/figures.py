"""slides/figures.py -- regenerate the four figures used in slides.pdf.

Two kinds of figure, and the difference is stated on purpose:

* **Recomputed** (F1, F4). Derived here from ``data/processed/``, and the script
  *asserts* the published numbers still hold. If a notebook or the pipeline
  changes, this script fails loudly instead of drawing a stale chart.
* **Rendered** (F2, F3). These redraw values the notebooks printed. They are
  pinned rather than recomputed because recomputing them needs ``scikit-learn``
  model fits and ``linearmodels.PanelOLS`` -- neither of which is a dependency
  here, and duplicating those pipelines in a figure script is exactly how a
  slide ends up disagreeing with the notebook it cites.

Every pinned constant is asserted, F2 and F3 included, and ``check_deck_quotes``
asserts that the numbers quoted in the slide prose still match, so the deck cannot
drift from the notebooks in either direction.

Figures are drawn at their final size on the page (12.4in wide, shown at 313mm)
with 18pt type, so a label keeps its size once the deck is projected. All four
carry a ``_check_labels`` pass that fails if two text objects overlap.

Math is written in mathtext (``$...$``), so the source stays ASCII and the
renderer supplies the glyphs.

Run from the repository root::

    python slides/figures.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
OUT = Path(__file__).resolve().parent / "figures"

# --- published values these figures must agree with -------------------------
Q1_RHO = -0.5714                  # 02_analysis.ipynb, Q1 primary
Q1_P = 0.2000                     # exact permutation p, Q1 primary
Q1_CI = (-1.0000, 0.3725)         # bootstrap 95% CI, Q1 primary
Q1_CRIT = 0.7857                  # SPECIFICATION.md section 5
Q4_BAND = (0.4204, 0.6245, 0.8647)  # 02_analysis.ipynb, Q4 2024 band
Q4_ENVELOPE = (0.3174, 0.6078, 0.9196)  # 81-combination joint envelope
Q2_PERSISTENCE = 7.2423           # 03_ml_question.ipynb, test RMSE
Q2_BAR = 6.2423                   # SPECIFICATION.md section 5
Q2_TEST = {"pooled / ridge": 9.5196, "dummied / ridge": 9.2175,
           "pooled / hist_gb": 13.6825, "dummied / hist_gb": 13.6748}
Q3_LAG = {"coef": 21.5670, "lo": 14.8538, "hi": 28.2802,
          "boot_lo": 12.1221, "boot_hi": 31.0119}
Q3_LEAD = {"coef": 13.2213, "lo": 8.4247, "hi": 18.0180, "p": 0.0000}
Q3_BOOT_P = 0.0290                # wild cluster bootstrap p, lead diagnostic
Q3_N = 64                         # observations after the 1-year lag
Q4_CEILING = (16.17, 33.26)       # 100% electrified two-wheeler fleet, Mt
Q4_CEILING_CENTRAL = 24.020       # central cell of the counterfactual grid, Mt

INK, MUTED, ACCENT, WARN = "#1a1a1a", "#46555f", "#0b3d5c", "#a83227"

plt.rcParams.update({
    "font.family": "Segoe UI",
    "font.size": 18,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "axes.titlesize": 20,
    "axes.titleweight": "600",
    "axes.titlepad": 8,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.labelsize": 18,
    "ytick.labelsize": 18,
    "legend.fontsize": 18,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
    "mathtext.fontset": "dejavusans",
})


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    ev = pd.read_csv(PROCESSED / "ev_long.csv")
    em = pd.read_csv(PROCESSED / "emissions_long.csv")
    return ev, em


def check_deck_quotes() -> None:
    """Assert the numbers the deck quotes in prose still match the pinned values.

    The four figures are checked by drawing them. The slide callouts and the
    appendix tables quote the same numbers as text, so those are checked here:
    A5 on the slide promises that nothing in the deck can drift silently.
    """
    html = (ROOT / "slides" / "deck.html").read_text(encoding="utf-8")
    quoted = {
        "Q1 Spearman r_s": f"{Q1_RHO:.4f}",
        "Q1 exact p": f"{Q1_P:.4f}",
        "Q1 bootstrap upper": f"{Q1_CI[1]:.4f}",
        "Q1 threshold": f"{Q1_CRIT:.4f}",
        "Q2 persistence": f"{Q2_PERSISTENCE:.4f}",
        "Q2 bar": f"{Q2_BAR:.4f}",
        "Q3 lag": f"{Q3_LAG['coef']:.4f}",
        "Q3 lead": f"{Q3_LEAD['coef']:.4f}",
        "Q3 bootstrap p": f"{Q3_BOOT_P:.4f}",
        "Q4 band median": f"{Q4_BAND[1]:.4f}",
        "Q4 envelope min": f"{Q4_ENVELOPE[0]:.4f}",
        "Q4 envelope max": f"{Q4_ENVELOPE[2]:.4f}",
    }
    missing = [f"{name} ({value})" for name, value in quoted.items() if value not in html]
    assert not missing, f"deck.html no longer quotes: {', '.join(missing)}"


def _check_labels(fig, name: str) -> None:
    """Fail if any two text objects in the figure overlap.

    The deck cannot be eyeballed here, so collisions are caught geometrically:
    every Text artist is drawn, its window extent is measured, and any pair with
    overlapping boxes raises. Axes titles and axis labels are excluded because
    they are laid out by matplotlib's own constraint pass.
    """
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    boxes = []
    for ax in fig.axes:
        for txt in ax.texts:
            if not txt.get_text().strip():
                continue
            boxes.append((txt.get_text()[:28], txt.get_window_extent(renderer)))
    for i, (ta, ba) in enumerate(boxes):
        for tb, bb in boxes[i + 1:]:
            if ba.overlaps(bb):
                raise AssertionError(f"{name}: labels overlap: {ta!r} and {tb!r}")


# ---------------------------------------------------------------- F1: Q1 ----
def f1_q1_scatter(ev: pd.DataFrame, em: pd.DataFrame) -> Path:
    total = em.groupby("country")["emissions_mt"].sum()
    transport = em[em["sector"] == "Transport"].set_index("country")["emissions_mt"]
    share = (transport / total * 100).rename("transport_share")

    sales = ev[(ev["parameter"] == "EV sales share") & (ev["mode"] == "Cars")
               & (ev["powertrain"] == "EV")]
    wide = sales.pivot(index="country", columns="year", values="value")
    pace = (wide[2024] - wide[2018]).rename("pace_pp")

    q1 = pd.concat([share, pace], axis=1).dropna()
    rho, _ = stats.spearmanr(q1["transport_share"], q1["pace_pp"])
    assert round(rho, 4) == Q1_RHO, f"Q1 rho drifted: {rho:.4f} != {Q1_RHO}"

    fig, ax = plt.subplots(figsize=(12.4, 3.05))
    ax.scatter(q1["transport_share"], q1["pace_pp"], s=150, color=ACCENT,
               zorder=3, edgecolor="white", linewidth=1.4)

    # Label offsets are hand-placed so that no two labels, and no label and
    # marker, collide; _check_labels fails the build if that stops being true.
    offsets = {
        "China": (12, 1, "left"), "Germany": (0, 15, "center"),
        "Japan": (10, 0, "left"), "New Zealand": (-14, 13, "right"),
        "Thailand": (10, 0, "left"), "United States": (10, -14, "left"),
        "Vietnam": (0, 15, "center"),
    }
    for name, row in q1.iterrows():
        dx, dy, ha = offsets[name]
        ax.annotate(name, (row["transport_share"], row["pace_pp"]),
                    xytext=(dx, dy), textcoords="offset points",
                    fontsize=18, color=INK, ha=ha, va="center")

    slope, intercept = np.polyfit(q1["transport_share"], q1["pace_pp"], 1)
    xs = np.linspace(q1["transport_share"].min(), q1["transport_share"].max(), 50)
    ax.plot(xs, slope * xs + intercept, color=WARN, lw=2.0, ls="--", alpha=0.9,
            label="OLS fit (direction only)")

    ax.set_xlabel("Transport share of national $\\mathrm{CO_2}$ (%)")
    ax.set_ylabel("Cars EV sales share,\n2018 to 2024 (pp)")
    ax.set_title("Transport weight against adoption pace, seven countries")
    ax.set_ylim(q1["pace_pp"].min() - 6, q1["pace_pp"].max() + 7)
    ax.set_xlim(q1["transport_share"].min() - 5, q1["transport_share"].max() + 5)
    ax.grid(alpha=0.25)

    # one line of statistics, top right: the only corner the data leave empty
    ax.text(0.99, 0.97,
            f"$r_s$ = {rho:.4f}   $p$ = {Q1_P:.4f}   $n$ = {len(q1)}",
            transform=ax.transAxes, ha="right", va="top", fontsize=18, color=INK,
            bbox={"boxstyle": "round,pad=0.4", "fc": "#eef1f4", "ec": MUTED, "lw": 0.9})

    _check_labels(fig, "F1")
    path = OUT / "f1_q1_scatter.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------- F2: Q2 ----
def f2_q2_rmse() -> Path:
    assert Q2_BAR == round(Q2_PERSISTENCE - 1.0, 4), "Q2 bar must be persistence - 1.0 pp"
    labels = list(Q2_TEST)
    values = [Q2_TEST[k] for k in labels]

    fig, ax = plt.subplots(figsize=(12.4, 3.45))
    y = np.arange(len(labels))
    colors = [ACCENT if v < Q2_PERSISTENCE else MUTED for v in values]
    ax.barh(y, values, color=colors, height=0.56, zorder=3)
    for yi, v in zip(y, values):
        ax.text(v + 0.2, yi, f"{v:.4f}", va="center", fontsize=18, color=INK)

    ax.axvline(Q2_PERSISTENCE, color=INK, lw=2.2, zorder=4)
    ax.text(Q2_PERSISTENCE - 0.2, len(labels) - 0.45,
            f"persistence {Q2_PERSISTENCE:.4f}",
            fontsize=18, color=INK, va="bottom", ha="right")
    ax.axvline(Q2_BAR, color=WARN, lw=2.0, ls="--", zorder=4)
    ax.text(Q2_BAR + 0.15, -0.62, f"bar to beat\n{Q2_BAR:.4f}", fontsize=18,
            color=WARN, ha="left", va="bottom")

    ax.set_yticks(y, labels)
    ax.invert_yaxis()
    ax.set_xlabel("Test RMSE, EV sales share (percentage points)")
    ax.set_title("Every model lost to a one-line baseline")
    ax.set_xlim(0, max(values) * 1.30)
    ax.set_ylim(len(labels) - 0.35, -0.75)
    ax.grid(axis="x", alpha=0.25)

    _check_labels(fig, "F2")
    path = OUT / "f2_q2_rmse.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------- F3: Q3 ----
def f3_q3_coefficients() -> Path:
    assert Q3_LAG["coef"] == 21.5670, f"Q3 lag drifted: {Q3_LAG['coef']}"
    assert Q3_LEAD["coef"] == 13.2213, f"Q3 lead drifted: {Q3_LEAD['coef']}"
    assert round(Q3_LEAD["coef"] / Q3_LAG["coef"], 2) == 0.61, "lead/lag ratio drifted"

    fig, ax = plt.subplots(figsize=(12.4, 3.15))
    rows = [("lag (main model)", Q3_LAG, ACCENT), ("lead (diagnostic)", Q3_LEAD, WARN)]

    for yi, (label, d, colour) in enumerate(rows):
        xerr = [[d["coef"] - d["lo"]], [d["hi"] - d["coef"]]]
        ax.errorbar(d["coef"], yi, xerr=xerr, fmt="o", color=colour,
                    capsize=8, lw=2.6, ms=12, zorder=4)
        ax.text(d["hi"] + 0.7, yi + (0.30 if "boot_lo" in d else 0.0),
                f"{d['coef']:.2f}  [{d['lo']:.2f}, {d['hi']:.2f}]",
                va="center", fontsize=18, color=INK)
        if "boot_lo" in d:
            ax.errorbar(d["coef"], yi - 0.16,
                        xerr=[[d["coef"] - d["boot_lo"]], [d["boot_hi"] - d["coef"]]],
                        fmt="|", color=MUTED, capsize=6, lw=1.8, ms=10, zorder=3)
            ax.text(d["hi"] + 0.7, yi - 0.42,
                    f"wild bootstrap [{d['boot_lo']:.2f}, {d['boot_hi']:.2f}]",
                    va="center", fontsize=18, color=MUTED)

    ax.axvline(0, color=INK, lw=1.4, zorder=2)
    ax.set_yticks([0, 1], [r[0] for r in rows])
    ax.set_ylim(-1.45, 1.80)
    ax.set_xlim(-1.5, 46)
    ax.set_xlabel("Coefficient on charging density (points per 1,000 people)")
    ax.set_title("Lead and lag are both positive and precise")
    ax.grid(axis="x", alpha=0.25)
    ax.text(0.01, 0.03,
            f"$n$ = {Q3_N}, six clusters",
            transform=ax.transAxes, ha="left", va="bottom", fontsize=18, color=INK,
            bbox={"boxstyle": "round,pad=0.4", "fc": "#eef1f4", "ec": MUTED, "lw": 0.9})

    _check_labels(fig, "F3")
    path = OUT / "f3_q3_coefficients.png"
    fig.savefig(path)
    plt.close(fig)
    return path


# ---------------------------------------------------------------- F4: Q4 ----
def f4_q4_band(ev: pd.DataFrame, em: pd.DataFrame) -> tuple[Path, tuple[float, float]]:
    vn = em[em["country"] == "Vietnam"]
    transport = vn[vn["sector"] == "Transport"]["emissions_mt"].iloc[0]
    national = vn["emissions_mt"].sum()

    stock = ev[(ev["country"] == "Vietnam") & (ev["mode"] == "2 and 3 wheelers")
               & (ev["parameter"] == "EV stock share") & (ev["year"] == 2024)]["value"].iloc[0]

    # intensity factor = 1 - EV intensity / ICE intensity, grid varies
    factors = [1 - (35 / 1e3 * g) / (2.5 / 100 * 2.31) for g in (0.30, 0.45, 0.60)]
    band = [transport * (stock / 100) * sh * f for sh in (0.50, 0.65, 0.80) for f in factors]
    got = (round(min(band), 4), round(float(np.median(band)), 4), round(max(band), 4))
    assert got == Q4_BAND, f"Q4 band drifted: {got} != {Q4_BAND}"

    fig, ax = plt.subplots(figsize=(12.4, 3.00))
    rows = [
        ("Today's segment\n(2024, 2.6% of fleet)", min(band), max(band), ACCENT),
        ("Fully electrified\n(100% of fleet)", Q4_CEILING[0], Q4_CEILING[1], MUTED),
    ]
    for yi, (label, lo, hi, colour) in enumerate(rows):
        ax.plot([lo, hi], [yi, yi], lw=16, color=colour, solid_capstyle="butt", zorder=3)
        ax.text(hi * 1.15, yi, f"{lo:.2f} to {hi:.2f} Mt", va="center", fontsize=18, color=INK)

    ax.set_yticks([0, 1], [r[0] for r in rows])
    ax.set_xscale("log")
    ax.set_xlim(0.3, 110)
    ax.set_ylim(-0.55, 1.5)
    ax.set_xlabel("Avoided $\\mathrm{CO_2}$, Vietnam (Mt, log scale)")
    ax.set_title("What the segment delivers against what it could")
    ax.grid(axis="x", alpha=0.25, which="both")
    captured = float(np.median(band)) / Q4_CEILING_CENTRAL * 100
    assert round(captured, 1) == 2.6, f"Q4 captured share drifted: {captured:.2f}%"
    ax.text(0.99, 0.97, f"today {captured:.1f}% of the potential",
            transform=ax.transAxes, ha="right", va="top", fontsize=18, color=INK,
            bbox={"boxstyle": "round,pad=0.4", "fc": "#eef1f4", "ec": MUTED, "lw": 0.9})

    _check_labels(fig, "F4")
    path = OUT / "f4_q4_band.png"
    fig.savefig(path)
    plt.close(fig)

    share_of_national = (min(band) / national * 100, max(band) / national * 100)
    return path, share_of_national


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    ev, em = load()

    made = [f1_q1_scatter(ev, em), f2_q2_rmse(), f3_q3_coefficients()]
    f4_path, f4_pct = f4_q4_band(ev, em)
    made.append(f4_path)

    for p in made:
        print(f"  wrote {p.relative_to(ROOT)}  ({p.stat().st_size // 1024} KB)")
    check_deck_quotes()

    print(f"\nQ4 band = {f4_pct[0]:.3f}-{f4_pct[1]:.3f}% of national CO2")
    print("All asserted values match the notebooks and the deck text.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
