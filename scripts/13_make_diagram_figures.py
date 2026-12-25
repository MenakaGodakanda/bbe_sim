#!/usr/bin/env python3
"""Figure 5 (architecture) and Figure 15 (Tornado Cash record and link to the evidence). No data needed.
Usage: python3 scripts/13_make_diagram_figures.py [--out outputs]"""
import argparse, os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(ROOT, "outputs")); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
RED="#b03a2e"; BLUE="#1f618d"; GREY="#566573"; GREEN="#1e8449"; AMBER="#b9770e"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8})

def box(ax, x, y, w, h, title, lines, col, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.01,rounding_size=0.02", fc="white", ec=col, lw=1.4, ls="--" if dashed else "-"))
    ax.text(x + w/2, y + h - 0.045, title, ha="center", va="top", weight="bold", color=col, fontsize=8.5)
    ax.text(x + w/2, y + h - 0.12, "\n".join(lines), ha="center", va="top", fontsize=7.3, color="#1b2631", linespacing=1.35)
def arrow(ax, p, q, col=GREY, dashed=False, txt=None):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=10, color=col, lw=1.3, ls="--" if dashed else "-"))
    if txt: ax.text((p[0]+q[0])/2, (p[1]+q[1])/2 + 0.03, txt, ha="center", fontsize=6.8, color=col)

# ---------------- Figure 5 ----------------
fig, ax = plt.subplots(figsize=(7.4, 3.6)); ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")
box(ax, 0.01, 0.40, 0.21, 0.5, "1. Data", ["download public", "bridge records and", "sanctions list", "check checksums", "build ledger (integer", "micro-USD, one row", "per transfer)"], BLUE)
box(ax, 0.29, 0.40, 0.21, 0.5, "2. Policy", ["policy engine (Alg. 1)", "seeded replay (Alg. 4)", "attacker model", "(Eq. 3, 4; Alg. 3)"], BLUE)
box(ax, 0.29, 0.02, 0.21, 0.32, "3. Linking", ["candidate sets,", "weights 1/k,", "threshold π (Alg. 2)"], BLUE)
box(ax, 0.58, 0.40, 0.21, 0.5, "4. Analysis", ["experiments E1 to E6", "sensitivity S1 to S6", "robustness R1 to R3", "bootstrap intervals"], BLUE)
box(ax, 0.84, 0.40, 0.15, 0.5, "Outputs", ["tables", "figures", "CSV files"], GREEN)
box(ax, 0.01, 0.02, 0.21, 0.30, "Verification suite", ["synthetic cases with", "known answers"], AMBER, dashed=True)
arrow(ax, (0.22, 0.65), (0.29, 0.65)); arrow(ax, (0.50, 0.65), (0.58, 0.65)); arrow(ax, (0.79, 0.65), (0.84, 0.65))
arrow(ax, (0.395, 0.34), (0.395, 0.40)); arrow(ax, (0.50, 0.17), (0.64, 0.40))
arrow(ax, (0.22, 0.17), (0.29, 0.17), AMBER, True); arrow(ax, (0.15, 0.32), (0.31, 0.42), AMBER, True)
ax.text(0.01, 0.97, "solid: flow of real data    dashed: checks only, nothing passes back into the results", fontsize=7, color=GREY, va="top")
fig.savefig(os.path.join(a.out, "fig_architecture.png"), dpi=300, bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---------------- Figure 15 ----------------
fig = plt.figure(figsize=(7.4, 5.0)); gs = fig.add_gridspec(2, 1, height_ratios=[1, 1.25], hspace=0.12)
ax = fig.add_subplot(gs[0]); ax.set_xlim(2022.2, 2026.0); ax.set_ylim(-1.5, 1.9); ax.axis("off")
ax.plot([2022.5, 2025.7], [0, 0], color=GREY, lw=1.5)
ev = [(2022.6, "2022", "Tornado Cash sanctioned;\nCoin Center v. Treasury\nchallenges the sanctions", 1), (2024.9, "26 Nov 2024", "Fifth Circuit (Van Loon):\nsmart contracts are not\n“property”", -1),
      (2025.22, "21 Mar 2025", "Treasury removes\nTornado Cash from\nthe sanctions list", 1), (2025.5, "3 Jul 2025", "Eleventh Circuit ends\nthe Coin Center appeal", -1)]
for x, d, t, s in ev:
    ax.plot([x], [0], "o", color=BLUE, ms=6, zorder=3); ax.plot([x, x], [0, 0.35*s], color=BLUE, lw=1)
    ha = {"26 Nov 2024": "right", "3 Jul 2025": "left"}.get(d, "center")
    ax.text(x + (0.04 if ha == "right" else -0.04 if ha == "left" else 0), 0.45*s, f"{d}\n{t}", ha=ha, va="bottom" if s > 0 else "top", fontsize=7, color="#1b2631")
ax.text(2022.2, 1.9, "(a) Public record cited in the text", weight="bold", fontsize=8.5, va="top")
ax2 = fig.add_subplot(gs[1]); ax2.axis("off"); ax2.set_xlim(0, 1); ax2.set_ylim(0, 1)
ax2.text(0, 0.97, "(b) Alleged harm, the BBE property that addresses it, and the evidence", weight="bold", fontsize=8.5, va="top")
cols = [0.0, 0.30, 0.64]; heads = ["Alleged harm", "BBE property", "Evidence in this paper"]
rows = [("Users cannot refuse\nincoming transfers", "Attacker pays at least\nδ + c per flagged account", "Theorem 1; Sections 4.3, 4.9"),
        ("One tainted unit flags\nthe recipient (poison)", "Floor δ: dust below δ\ncannot flag by itself", "$1,000 flags 19,999 accounts\n(poison) vs at most 9 (BBE)"),
        ("Flag based on contact,\nnot contestable", "Explicit thresholds (δ, θ)\nthat anyone can recompute", "Equation (2); Section 3.3")]
for c, h in zip(cols, heads): ax2.text(c + 0.01, 0.84, h, weight="bold", fontsize=7.8, color=BLUE)
ax2.plot([0, 1], [0.80, 0.80], color=BLUE, lw=1)
for i, r in enumerate(rows):
    y = 0.62 - i * 0.26
    for c, t in zip(cols, r): ax2.text(c + 0.01, y, t, fontsize=7.3, va="center", linespacing=1.3)
    ax2.plot([0, 1], [y - 0.13, y - 0.13], color="#d5d8dc", lw=0.7)
ax2.text(0, -0.02, "The dusting allegation was never decided by a court; the case is evidence for the threat model only.", fontsize=7, color=GREY, style="italic", va="top")
fig.savefig(os.path.join(a.out, "fig_tornado_cash.png"), dpi=300, bbox_inches="tight", facecolor="white"); plt.close(fig)
print("written to", a.out)
