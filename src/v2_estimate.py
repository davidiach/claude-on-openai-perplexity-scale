"""Version 2 (4 Dec 2026): adds Anthropic's own published loss and AECI figures.

Run:  python src/v2_estimate.py
Writes results/v2/estimates.csv, estimates.json, loss_change.csv and diagnostics.txt.

Left-hand question: where would each Claude model sit on OpenAI's loss scale if
capability is the bridge? Right-hand question: how far has each lab's real loss
moved on its own data? See README.md, section "Version 2".
"""
import csv
import io
import json
import numpy as np
from common import DATA, RESULTS, rows

SEED = 7
N = 40_000
LOCAL = 0.5                       # as in v1: share of Epoch's published sd that is model-specific
SLOPE_LO, SLOPE_HI = 1.0, 1.6     # Epoch points per 0.01 of loss beyond the curve's top end
SLOPE_MID = (SLOPE_LO + SLOPE_HI) / 2
AECI_SD_INTERNAL = 0.90           # local sd of an internal model's AECI (system card, 6 Nov fit)
AECI_SD_RELEASED = 0.70           # same for Fable/Mythos 5.2
V2 = DATA / "v2"
OUT = RESULTS / "v2"

out = io.StringIO()
def say(*a):
    print(*a); print(*a, file=out)

def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

rng = np.random.default_rng(SEED)
ECI = {}
for r in read(V2 / "epoch_eci_subset.csv"):
    e = float(r["eci"])
    ECI[r["model"]] = (e, float(r["eci_ci_low"] or e), float(r["eci_ci_high"] or e), r["date"])
aeci_rows = read(V2 / "anthropic_aeci.csv")
AECI = {r["model"]: float(r["aeci"]) for r in aeci_rows}

# --- OpenAI's curve, on Epoch's index (public settings for every model) -------------------------
curve = [(r["epoch_model"], float(r["log_perplexity"])) for r in rows("openai_product_to_base.csv") if r["on_2026_curve"] == "yes"]
ce = np.array([ECI[n][0] for n, _ in curve]); cl = np.array([l for _, l in curve])
csd = np.array([(ECI[n][2] - ECI[n][1]) / 3.92 for n, _ in curve])
say("OpenAI curve on Epoch ECI (4 Dec snapshot):")
for (n, l), e in zip(curve, ce):
    say(f"  {n:14s} ECI {e:6.2f}  loss {l:.3f}")
say("segment slopes, ECI per 0.01 of loss:", (np.diff(ce) / (-np.diff(cl)) / 100).round(2))

def to_loss(e, ce=ce, cl=cl, slope=SLOPE_MID):
    e = np.asarray(e, float); res = np.interp(e, ce, cl)
    hi = e > ce[-1]; res[hi] = cl[-1] - (e[hi] - ce[-1]) / slope / 100
    lo = e < ce[0];  res[lo] = cl[0] + (ce[0] - e[lo]) / slope / 100
    return res

def mc(e_draws):
    res = np.empty(N)
    for i in range(N):
        c = np.sort(ce + rng.normal(0, csd * LOCAL))
        res[i] = to_loss([e_draws[i]], c, cl, rng.uniform(SLOPE_LO, SLOPE_HI))[0]
    return res

# --- OpenAI's curve on Anthropic's index, for the face-value reading ---------------------------
ac = [("GPT-5", 0.893), ("GPT-5.2", 0.888), ("GPT-5.4", 0.871), ("GPT-5.5", 0.848), ("GPT-5.6 Sol", 0.828), ("GPT-6 Astra", 0.783), ("GPT-6.2 Astra", 0.761)]
ae = np.array([AECI[n] for n, _ in ac]); al = np.array([l for _, l in ac])
oa_pairs = [(AECI[r["model"]], ECI[r["epoch_model"]][0]) for r in aeci_rows if r["lab"] == "OpenAI" and r["month"] >= "2025-11" and r["epoch_model"]]
k_oa = 1 / np.polyfit([p[0] for p in oa_pairs], [p[1] for p in oa_pairs], 1)[0]     # AECI points per Epoch point, OpenAI models
say(f"\nOpenAI curve on AECI: slopes per 0.01 of loss {(np.diff(ae) / (-np.diff(al)) / 100).round(2)}; AECI per Epoch point for OpenAI models {k_oa:.2f}")
def face_value(a):
    """Read a Claude AECI straight off OpenAI's AECI curve (Claude at best internal settings, OpenAI at public settings)."""
    return float(to_loss([a], ae, al, SLOPE_MID * k_oa)[0])

# --- Released Claude models: Epoch-matched, as in v1 ---------------------------------------------
PUBLIC = [("Claude Opus 4.6", "Opus 4.6"), ("Claude Opus 4.7", "Opus 4.7"), ("Claude Opus 4.8", "Opus 4.8"), ("Claude Fable 5", "Fable 5"),
          ("Claude Opus 5", "Opus 5"), ("Claude Fable 5.1", "Fable 5.1"), ("Claude Opus 5.5", "Opus 5.5"), ("Claude Fable 5.2", "Fable 5.2")]
table, full = [], {}
say("\nReleased Claude models (Epoch-matched | AECI at face value):")
for n, short in PUBLIC:
    e, lo, hi, d = ECI[n]
    q = np.percentile(mc(rng.normal(e, (hi - lo) / 3.92 * LOCAL, N)), [10, 90])
    pt = float(to_loss([e])[0]); fv = face_value(AECI[short])
    full[n] = dict(date=d, point=pt, lo=float(q[0]), hi=float(q[1]), face=fv)
    table.append([n, "released", d, f"{e:.2f}", f"{pt:.3f}", f"{q[0]:.3f}", f"{q[1]:.3f}", f"{fv:.3f}", "Epoch ECI matched to OpenAI's curve"])
    say(f"  {n:18s} ECI {e:6.2f} -> {pt:.3f}  80% [{q[0]:.3f}, {q[1]:.3f}]   | AECI {AECI[short]:5.1f} -> {fv:.3f}")

# --- Internal models: AECI converted to an Epoch-equivalent using released Claude models ---------
cal = [(AECI[r["model"]], ECI[r["epoch_model"]][0], r["model"]) for r in aeci_rows
       if r["lab"] == "Anthropic" and r["series"] == "released_frontier" and r["month"] >= "2025-11"]
A = np.array([c[0] for c in cal]); E = np.array([c[1] for c in cal])
b, a = np.polyfit(A, E, 1); res = E - (a + b * A); rsd = res.std(ddof=2)
se_b = rsd / np.sqrt(((A - A.mean()) ** 2).sum())
say(f"\nClaude calibration, Epoch = {a:.1f} + {b:.3f} x AECI on {len(cal)} released models (slope se {se_b:.3f}, residual sd {rsd:.2f})")
say("  residuals:", ", ".join(f"{m} {r:+.1f}" for (_, _, m), r in zip(cal, res)))
f52 = ECI["Claude Fable 5.2"]; A52 = AECI["Fable 5.2"]
say("\nInternal models (like-for-like | AECI at face value):")
for name, month in [("Internal model Aug 2026", "2026-08"), ("Internal model Sep 2026", "2026-09"), ("Internal model Nov 2026", "2026-11")]:
    Ai = AECI[name]
    anchor = f52[0] + b * (Ai - A52); line = a + b * Ai; centre = (anchor + line) / 2
    bd = rng.normal(b, se_b, N); w = rng.uniform(0, 1, N)
    e_anchor = rng.normal(f52[0], (f52[2] - f52[1]) / 3.92 * LOCAL, N) + bd * (rng.normal(Ai, AECI_SD_INTERNAL, N) - rng.normal(A52, AECI_SD_RELEASED, N))
    e_line = a + b * rng.normal(Ai, AECI_SD_INTERNAL, N) + rng.normal(0, rsd, N)
    e_eq = w * e_anchor + (1 - w) * e_line
    dr = mc(e_eq); q = np.percentile(dr, [10, 90]); pt = float(to_loss([centre])[0]); fv = face_value(Ai)
    full[name] = dict(date=month + "-01", point=pt, lo=float(q[0]), hi=float(q[1]), face=fv)
    table.append([name, "internal", month, f"{centre:.2f}", f"{pt:.3f}", f"{q[0]:.3f}", f"{q[1]:.3f}", f"{fv:.3f}", "AECI converted to an Epoch-equivalent, then matched to OpenAI's curve"])
    say(f"  {name}: AECI {Ai:.1f}; Epoch-equivalent {centre:.1f} (anchor {anchor:.1f}, line {line:.1f}) -> {pt:.3f}  80% [{q[0]:.3f}, {q[1]:.3f}]   | face value {fv:.3f}")
    say(f"      share of draws below OpenAI's internal model (0.732): {(dr < 0.732).mean():.2f}; below GPT-6.2 Astra (0.761): {(dr < 0.761).mean():.2f}")

# --- Real loss, each lab on its own data ----------------------------------------------------------
loss = {r["model"]: float(r["loss"]) for r in read(V2 / "anthropic_loss.csv")}
ol = {r["label"]: float(r["log_perplexity"]) for r in rows("openai_log_perplexity.csv")}
say("\nReal loss, change since the best released model of Dec 2025 (GPT-5.2 0.888; Opus 4.5 0.264), and since Mar 2023 (GPT-4 0.913; Claude 1 0.313):")
chg = []
for lab, n, now, b25, b23 in [("OpenAI", "GPT-6.2 Astra (released)", ol["GPT-6.2 Astra"], 0.888, 0.913), ("OpenAI", "Internal model", ol["Internal model"], 0.888, 0.913),
                              ("Anthropic", "Fable 5.2 (released)", loss["Fable 5.2"], 0.264, 0.313), ("Anthropic", "Internal model Sep 2026", loss["Internal model Sep 2026"], 0.264, 0.313),
                              ("Anthropic", "Internal model Nov 2026", loss["Internal model Nov 2026"], 0.264, 0.313)]:
    c25, c23 = 100 * (now / b25 - 1), 100 * (now / b23 - 1)
    chg.append([lab, n, f"{now:.3f}", f"{c25:.1f}", f"{c23:.1f}"])
    say(f"  {lab:9s} {n:26s} {now:.3f}   {c25:+.1f}%   {c23:+.1f}%")
d_oa, d_an, d_an_i = 100 * (1 - 0.761 / 0.888), 100 * (1 - loss["Fable 5.2"] / 0.264), 100 * (1 - loss["Internal model Nov 2026"] / 0.264)
say("\nCapability gained per 1% fall in own loss, Dec 2025 to latest released model:")
say(f"  AECI:  OpenAI {(AECI['GPT-6.2 Astra'] - AECI['GPT-5.2']) / d_oa:.2f}   Anthropic {(AECI['Fable 5.2'] - AECI['Opus 4.5']) / d_an:.2f}")
say(f"  Epoch: OpenAI {(ECI['GPT-6.2 Astra'][0] - ECI['GPT-5.2'][0]) / d_oa:.2f}   Anthropic {(ECI['Claude Fable 5.2'][0] - ECI['Claude Opus 4.5'][0]) / d_an:.2f}")
say("Capability moving at constant loss inside Anthropic (AECI): "
    f"Opus 4.5 -> 4.6 {AECI['Opus 4.6'] - AECI['Opus 4.5']:+.1f} at 0.264; 3.5 -> 3.7 Sonnet {AECI['3.7 Sonnet'] - AECI['3.5 Sonnet']:+.1f} at 0.279")
say(f"Different base, same capability: Opus 5 loss {loss['Opus 5']:.3f}, AECI {AECI['Opus 5']}; Fable 5 loss {loss['Fable 5']:.3f}, AECI {AECI['Fable 5']}")
say("Gap between the labs on the two indices (Claude minus the nearest OpenAI model):")
for c, o in [("Opus 4.6", "GPT-5.4"), ("Opus 4.8", "GPT-5.5"), ("Fable 5", "GPT-5.6 Sol"), ("Opus 5.5", "GPT-6 Astra"), ("Fable 5.2", "GPT-6.2 Astra")]:
    say(f"  {c:9s} vs {o:13s}  AECI {AECI[c] - AECI[o]:+.1f}   Epoch {ECI['Claude ' + c][0] - ECI[o][0]:+.1f}")

OUT.mkdir(parents=True, exist_ok=True)
with open(OUT / "estimates.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.writer(f)
    wr.writerow(["model", "status", "date", "epoch_eci_or_equivalent", "loss_equivalent", "range80_low", "range80_high", "loss_equivalent_aeci_face_value", "basis"])
    wr.writerows(table)
with open(OUT / "loss_change.csv", "w", newline="", encoding="utf-8") as f:
    wr = csv.writer(f); wr.writerow(["lab", "model", "loss_own_scale", "pct_change_since_dec_2025", "pct_change_since_mar_2023"]); wr.writerows(chg)
(OUT / "estimates.json").write_text(json.dumps(full, indent=1), encoding="utf-8")
(OUT / "diagnostics.txt").write_text(out.getvalue(), encoding="utf-8")
