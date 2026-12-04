"""Draw the version 2 chart.

Run:  python src/v2_estimate.py && python src/v2_chart.py
Writes results/v2/claude_on_openai_scale_v2.png (2400 x 1350).
"""
import csv
import datetime as dt
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as md
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from common import DATA, RESULTS, rows

plt.rcParams["font.family"] = ["Inter", "DejaVu Sans"]
SURF, INK, INK2, MUTE, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#8a8983", "#e7e6e1", "#c9c8c2"
BLUE, ORNG, ORNG_L = "#2a78d6", "#eb6834", "#f6b79d"
D = lambda s: dt.datetime.strptime(s, "%Y-%m-%d")
OUT = RESULTS / "v2"
est = json.loads((OUT / "estimates.json").read_text(encoding="utf-8"))
oa_rows = [r for r in rows("openai_log_perplexity.csv") if r["plot_date"]]
OA = [(r["label"], r["plot_date"], float(r["log_perplexity"])) for r in oa_rows if r["released"] == "yes"]
INT = next((r["plot_date"], float(r["log_perplexity"])) for r in oa_rows if r["released"] == "no")
with open(DATA / "v2" / "anthropic_loss.csv", newline="", encoding="utf-8") as f:
    AL = list(csv.DictReader(f))
SHORT = {"GPT-5.3-Codex / 5.4": "GPT-5.4"}
CL = ["Claude Opus 4.6", "Claude Opus 4.7", "Claude Opus 4.8", "Claude Fable 5", "Claude Opus 5", "Claude Fable 5.1", "Claude Opus 5.5", "Claude Fable 5.2"]
INTERNAL = ["Internal model Aug 2026", "Internal model Sep 2026", "Internal model Nov 2026"]

fig = plt.figure(figsize=(12, 6.75), dpi=200, facecolor=SURF)

def style(ax):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(AXIS); ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(axis="y", length=0, labelsize=10, labelcolor=INK2, pad=5)
    ax.tick_params(axis="x", length=3.5, color=AXIS, labelsize=10, labelcolor=INK2, pad=5)

# ------------------------------------------------------------------ left: capability-equivalent estimate
ax = fig.add_axes([0.052, 0.205, 0.575, 0.515], facecolor=SURF); style(ax)
ax.set_xlim(D("2025-11-20"), D("2027-03-26")); ax.set_ylim(0.676, 0.902)
ax.axhspan(0.68, 0.70, color=BLUE, alpha=0.07, lw=0)
ax.text(D("2025-11-27"), 0.690, "OpenAI’s “?” window, 0.68–0.70", color=INK2, fontsize=9, va="center")
for y in (0.70, 0.75, 0.80, 0.85, 0.90):
    ax.axhline(y, color=GRID, lw=0.8, zorder=0)
ax.set_yticks([0.70, 0.75, 0.80, 0.85, 0.90]); ax.set_yticklabels(["0.70", "0.75", "0.80", "0.85", "0.90"])
ticks = [D(f"2026-{m:02d}-01") for m in (1, 3, 5, 7, 9, 11)]
ax.set_xticks(ticks); ax.set_xticklabels(["Jan\n2026", "Mar", "May", "Jul", "Sep", "Nov"])
ax.set_ylabel("Base-model log-perplexity  (lower is better)", fontsize=10, color=INK2, labelpad=7)

ox = [D(d) for _, d, _ in OA]; oy = [l for *_, l in OA]
ax.plot(ox, oy, color=BLUE, lw=2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
ax.scatter(ox, oy, s=52, color=BLUE, edgecolor=SURF, linewidth=1.5, zorder=4)
ax.scatter([D(INT[0])], [INT[1]], s=66, marker="s", facecolor=SURF, edgecolor=BLUE, linewidth=2, zorder=4)
olab = {"GPT-5.2": (-2, -12, "left"), "GPT-5.4": (-6, -10, "right"), "GPT-5.5": (-7, -8, "right"), "GPT-5.6 Sol": (4, 17, "left")}
for n, d, l in OA:
    n = SHORT.get(n, n)
    if n in olab:
        dx, dy, ha = olab[n]
        ax.annotate(n, (D(d), l), xytext=(dx, dy), textcoords="offset points", ha=ha, va="top", fontsize=9, color=INK2)

ga = next(o for o in OA if o[0] == "GPT-6 Astra")
ax.plot([D(ga[1]) + dt.timedelta(days=3), D("2026-09-13")], [ga[2] - 0.004, 0.7655], color=MUTE, lw=0.8, zorder=1)
ax.text(D("2026-09-15"), 0.7655, "GPT-6 Astra", fontsize=9, color=INK2, va="top", ha="left")

for n in CL:
    r = est[n]; x = D(r["date"])
    ax.plot([x, x], [r["lo"], r["hi"]], color=ORNG_L, lw=2, solid_capstyle="round", zorder=2)
    ax.scatter([x], [r["point"]], s=52, color=ORNG, edgecolor=SURF, linewidth=1.5, zorder=5)
clab = {"Claude Opus 4.6": (6, 8, "left"), "Claude Opus 4.8": (7, 6, "left"), "Claude Fable 5": (-8, -14, "right"), "Claude Opus 5.5": (7, 9, "left")}
for n, (dx, dy, ha) in clab.items():
    r = est[n]
    ax.annotate(n.replace("Claude ", ""), (D(r["date"]), r["point"]), xytext=(dx, dy), textcoords="offset points", ha=ha, va="bottom", fontsize=9, color=INK2)

for n in INTERNAL:
    r = est[n]; x = D(r["date"]); hero = n.endswith("Nov 2026")
    ax.plot([x, x], [min(r["lo"], r["face"]), r["lo"]], color=ORNG, lw=1, ls=(0, (1, 2)), zorder=4)
    ax.plot([x, x], [r["lo"], r["hi"]], color=ORNG, lw=2.4 if hero else 2, solid_capstyle="round", zorder=5)
    ax.scatter([x], [r["point"]], s=165 if hero else 80, marker="D", facecolor=SURF, edgecolor=ORNG, linewidth=2.6 if hero else 2, zorder=6)
    ax.plot([x], [r["face"]], marker="_", ms=10, mew=2.2, color=ORNG, zorder=6)

nov, sep, aug = est[INTERNAL[2]], est[INTERNAL[1]], est[INTERNAL[0]]
tx = D("2026-10-12")
ax.annotate("", (D(nov["date"]), nov["point"]), xytext=(tx, 0.7165), arrowprops=dict(arrowstyle="-", color=MUTE, lw=0.8, shrinkA=0, shrinkB=9), zorder=1)
ax.text(tx, 0.7228, "Anthropic internal model, Nov 2026 ", ha="right", va="top", fontsize=11.5, fontweight="bold", color=INK)
ax.text(tx, 0.7112, f"about {nov['point']:.2f} (range {nov['lo']:.2f}–{nov['hi']:.2f}); {nov['face']:.2f} at face value ", ha="right", va="top", fontsize=9.5, color=INK2)
ax.annotate(f"Internal, Sep · about {sep['point']:.3f}", (D(sep["date"]), sep["point"]), xytext=(-9, -2), textcoords="offset points", ha="right", va="center", fontsize=9, color=INK2)
ax.annotate("Internal, Aug", (D(aug["date"]), aug["point"]), xytext=(-8, -2), textcoords="offset points", ha="right", va="center", fontsize=9, color=INK2)

def side(y_pt, y_lab, title, sub, mk, mfc, mec, x_pt):
    xe, xt, xl = D("2026-12-12"), D("2026-12-24"), D("2027-01-05")
    ax.plot([x_pt, xe], [y_pt, y_lab], color=MUTE, lw=0.8, zorder=1)
    ax.plot([xt], [y_lab], marker=mk, ms=7.5, mfc=mfc, mec=mec, mew=1.6, zorder=6)
    ax.text(xl, y_lab - 0.0004, title, fontsize=10, fontweight="bold", color=INK, va="bottom", ha="left")
    ax.text(xl, y_lab + 0.0014, sub, fontsize=9, color=INK2, va="top", ha="left")

top = OA[-1]; f52 = est["Claude Fable 5.2"]
side(top[2], 0.786, top[0], f"published · {top[2]:.3f}", "o", BLUE, SURF, D(top[1]) + dt.timedelta(days=6))
side(f52["point"], 0.7585, "Claude Fable 5.2", f"estimate · about {f52['point']:.2f}", "o", ORNG, SURF, D(f52["date"]) + dt.timedelta(days=17))
side(INT[1], 0.731, "OpenAI internal", f"published · {INT[1]:.3f}", "s", SURF, BLUE, D(INT[0]) + dt.timedelta(days=6))

ax.text(D("2026-08-06"), 0.897, "How to read a Claude point", fontsize=9.5, fontweight="bold", color=INK, va="top")
ax.text(D("2026-08-06"), 0.8885, "It scores about as capable as an OpenAI model whose\nbase loss is the value shown. It is not Anthropic’s loss.", fontsize=9, color=INK2, va="top", linespacing=1.3)

# ------------------------------------------------------------------ right: real loss, rebased
bx = fig.add_axes([0.703, 0.205, 0.272, 0.515], facecolor=SURF); style(bx)
bx.set_xlim(D("2025-11-08"), D("2027-01-22")); bx.set_ylim(-20.5, 1.2)
for y in (0, -5, -10, -15, -20):
    bx.axhline(y, color=GRID, lw=0.8, zorder=0)
bx.set_yticks([0, -5, -10, -15, -20]); bx.set_yticklabels(["0%", "−5%", "−10%", "−15%", "−20%"])
bx.set_xticks([D("2026-01-01"), D("2026-05-01"), D("2026-09-01")]); bx.set_xticklabels(["Jan\n2026", "May", "Sep"])
pct = lambda v, base: 100 * (v / base - 1)
bo = [pct(l, 0.888) for *_, l in OA]
bx.plot(ox, bo, color=BLUE, lw=2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
bx.scatter(ox, bo, s=44, color=BLUE, edgecolor=SURF, linewidth=1.4, zorder=4)
bx.scatter([D(INT[0])], [pct(INT[1], 0.888)], s=58, marker="s", facecolor=SURF, edgecolor=BLUE, linewidth=2, zorder=4)
front = [r for r in AL if r["model"] in ("Opus 4.5", "Mythos Preview", "Fable 5.1", "Opus 5.5", "Fable 5.2")]
fx = [D(r["public_release"]) for r in front]; fy = [pct(float(r["loss"]), 0.264) for r in front]
bx.plot(fx, fy, color=ORNG, lw=2, solid_capstyle="round", solid_joinstyle="round", zorder=3)
bx.scatter(fx, fy, s=44, color=ORNG, edgecolor=SURF, linewidth=1.4, zorder=5)
ai = [r for r in AL if r["series"] == "internal"]
ix = [D(r["month"] + "-01") for r in ai]; iy = [pct(float(r["loss"]), 0.264) for r in ai]
bx.scatter(ix, iy, s=62, marker="D", facecolor=SURF, edgecolor=ORNG, linewidth=2, zorder=6)
lab = dict(fontsize=10, fontweight="bold", color=INK, textcoords="offset points")
bx.annotate(f"−{-bo[-1]:.0f}%", (ox[-1], bo[-1]), xytext=(9, 3), ha="left", va="center", **lab)
bx.annotate(f"−{-pct(INT[1], 0.888):.0f}%", (D(INT[0]), pct(INT[1], 0.888)), xytext=(9, 0), ha="left", va="center", **lab)
bx.annotate(f"−{-fy[-1]:.0f}%", (fx[-1], fy[-1]), xytext=(8, 7), ha="left", va="center", **lab)
bx.annotate(f"−{-iy[-1]:.0f}%", (ix[-1], iy[-1]), xytext=(-9, -6), ha="right", va="center", **lab)
bx.text(D("2027-01-20"), -0.55, "Base date matters: since\nMarch 2023, Anthropic −28%,\nOpenAI −20%. Datasets differ;\nonly the shapes compare.", fontsize=8.6, color=INK2, va="top", ha="right", linespacing=1.32)

# ------------------------------------------------------------------ headings, legend, footer
fig.text(0.03, 0.948, "Anthropic’s newest internal model lands near 0.72 on OpenAI’s perplexity scale", fontsize=20.5, fontweight="bold", color=INK, va="center")
fig.text(0.03, 0.895, "That is level with or just past OpenAI’s unreleased model (0.732). On real pretraining loss, OpenAI’s has fallen further this year.", fontsize=11.8, color=INK2, va="center")
h = [Line2D([], [], color=BLUE, lw=2, marker="o", ms=6.5, mec=SURF, mew=1.2), Line2D([], [], ls="", marker="s", ms=7, mfc=SURF, mec=BLUE, mew=1.8),
     Line2D([], [], color=ORNG, lw=2, marker="o", ms=6.5, mfc=ORNG, mec=SURF, mew=1.2), Line2D([], [], ls="", marker="D", ms=7.5, mfc=SURF, mec=ORNG, mew=2),
     Line2D([], [], ls="", marker="_", ms=11, mew=2.2, color=ORNG)]
lg = fig.legend(h, ["OpenAI, released", "OpenAI, internal", "Claude, released", "Anthropic, internal", "Internal, taking Anthropic’s index at face value"],
                loc="center left", bbox_to_anchor=(0.024, 0.838), ncol=5, frameon=False, fontsize=10, handlelength=1.8, columnspacing=1.8, handletextpad=0.6)
for t in lg.get_texts():
    t.set_color(INK2)
fig.text(0.052, 0.762, "Estimate: where Claude would sit on OpenAI’s loss scale", fontsize=11.5, fontweight="bold", color=INK, va="center")
fig.text(0.052, 0.735, "Matched on capability. Bars are 80% ranges.", fontsize=9.5, color=INK2, va="center")
fig.text(0.703, 0.762, "Measured: each lab’s real loss", fontsize=11.5, fontweight="bold", color=INK, va="center")
fig.text(0.703, 0.735, "Change since Dec 2025, on its own data.", fontsize=9.5, color=INK2, va="center")

fig.text(0.03, 0.083, "Left: a released Claude model sits at the loss of the OpenAI model with the same Epoch Capabilities Index score. Internal models have no Epoch score, so their scores on Anthropic’s index\n(Aug 175.8, Sep 181.8, Nov 186.3; Fable 5.2 179.4) are converted using released Claude models. Assumes both labs get the same lift from post-training. Treat gaps under about 0.02 as ties.",
         fontsize=8.4, color=INK2, va="center", linespacing=1.5)
fig.text(0.03, 0.032, "Sources: Anthropic (4 Dec 2026) and OpenAI (22 Nov 2026) posts on pretraining loss · Epoch AI ECI scores (4 Dec 2026).  Estimates made with Claude from public data.  Version 2.",
         fontsize=8.4, color=MUTE, va="center")
fig.savefig(OUT / "claude_on_openai_scale_v2.png", dpi=200, facecolor=SURF)
print("wrote", OUT / "claude_on_openai_scale_v2.png")
