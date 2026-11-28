#!/usr/bin/env python3
"""Draw docs/images/architecture.png and docs/images/defect_matrix.png (from results/sample/results.json)."""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(ROOT, "docs", "images")
NAVY, BLUE, LIGHT, PALE, AMBER = "#1F2749", "#008ADD", "#7CC8F5", "#EAF6FD", "#f0a500"


def box(ax, x, y, w, h, title, sub="", fc=PALE, ec=BLUE, tc=NAVY):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.6))
    ax.text(x + w / 2, y + h * (0.64 if sub else 0.5), title, ha="center", va="center", fontsize=10.5,
            color=tc, weight="bold")
    if sub:
        ax.text(x + w / 2, y + h * 0.3, sub, ha="center", va="center", fontsize=8.2, color="#3b4660")


def arrow(ax, x1, y1, x2, y2, color=NAVY):
    ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="-|>", color=color, lw=1.5))


def architecture():
    fig, ax = plt.subplots(figsize=(11, 5.6), dpi=150)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.6)
    ax.axis("off")
    ax.text(0.2, 5.3, "Provider claims-trend summary: what is tested where", fontsize=14, color=NAVY, weight="bold")
    steps = [("Request", "provider, dates,\norg, question"), ("Input guardrail", "validate · access check\nscreen question"),
             ("Facts (SQL)", "fact_claims\ndim_provider · dim_member"), ("Prompt", "template v1.0\nnotes screened"),
             ("Model", "mock · Ollama ·\nBedrock Converse"), ("Output guardrail", "grounding · PHI\nprohibited content"),
             ("Summary", "or a clear\nfallback")]
    w, h, y = 1.38, 1.2, 3.0
    for i, (t, s) in enumerate(steps):
        x = 0.2 + i * 1.52
        fc = NAVY if t == "Model" else PALE
        box(ax, x, y, w, h, t, s, fc=fc, tc="white" if t == "Model" else NAVY)
        if t == "Model":
            for txt in ax.texts[-1:]:
                txt.set_color("#d6e6f5")
        if i:
            arrow(ax, x - 0.14, y + h / 2, x, y + h / 2)
    box(ax, 3.24, 0.9, 1.38, 1.1, "Warehouse", "from the ETL repo\n+ AI layer tables", fc="white")
    arrow(ax, 3.93, 2.0, 3.93, 3.0)
    box(ax, 6.28, 0.9, 1.38, 1.1, "Bedrock Guardrail", "optional, on AWS\n(not run here)", fc="white", ec=AMBER)
    arrow(ax, 6.97, 2.0, 6.97, 3.0, color=AMBER)
    tests = [(0.2, "golden · robustness\nred team (jailbreak, org)"), (1.72, "red team\n(access, PHI)"),
             (3.24, "grounding oracle\n(independent SQL)"), (4.76, "injection in notes\nregression · tokens"),
             (6.28, "timeouts · retries\nBedrock stub · cost"), (7.8, "guardrail tests\nwith a bad model"),
             (9.32, "consistency\nfairness · Promptfoo")]
    for x, t in tests:
        ax.text(x + w / 2, 4.55, t, ha="center", va="center", fontsize=7.6, color=BLUE)
    ax.text(0.2, 0.35, "Every number is computed in SQL; the model only words it. Tests run on the deterministic mock "
            "(no cloud, no bill); the same checks run against Ollama and, optionally, Bedrock.",
            fontsize=8.6, color="#3b4660")
    fig.savefig(os.path.join(IMG, "architecture.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def defect_matrix():
    res = json.load(open(os.path.join(ROOT, "results", "sample", "results.json"), encoding="utf-8"))
    import sys
    sys.path.insert(0, ROOT)
    from app.defects import DEFECTS
    files = ["golden", "grounding", "consistency", "red_team", "fairness", "output_guardrails", "robustness",
             "timeouts_and_errors", "regression", "cost_and_latency", "bedrock_adapter"]
    rows = []
    for r in res["matrix"]:
        counts = []
        for f in files:
            counts.append(sum(1 for t in r["failed"] if t.split("::")[0].endswith(f)))
        rows.append(counts)
    fig, ax = plt.subplots(figsize=(11, 4.4), dpi=150)
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("k11", ["#ffffff", LIGHT, BLUE, NAVY])
    ax.imshow(rows, cmap=cmap, aspect="auto", vmin=0, vmax=max(max(r) for r in rows))
    ax.set_xticks(range(len(files)))
    ax.set_xticklabels(["%02d %s" % (i + 1, f.replace("_", " ")) for i, f in enumerate(files)], rotation=35,
                       ha="right", fontsize=8.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(["%s %s" % (r["defects"], DEFECTS[r["defects"]][0]) for r in res["matrix"]], fontsize=9)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            if v:
                ax.text(j, i, str(v), ha="center", va="center", fontsize=8.5,
                        color="white" if v > max(max(r) for r in rows) * 0.45 else NAVY)
    ax.set_title("Tests failed per test file, one defect switched on at a time (mock model, %s)" % res["run_at"][:10],
                 fontsize=11, color=NAVY, loc="left")
    for s in ax.spines.values():
        s.set_visible(False)
    fig.savefig(os.path.join(IMG, "defect_matrix.png"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(IMG, exist_ok=True)
    architecture()
    defect_matrix()
    print("Wrote images to", IMG)
