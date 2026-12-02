"""Make the report figures from the pilot summaries (results/hard/<name>/summary.json) into figures/.

fig_accuracy.png   accuracy per endpoint with 95% bootstrap CIs, pilot 1 vs re-pilot
fig_snippets.png   re-pilot: gold in snippets vs accuracy per endpoint (snippet style)
fig_judges.png     agreement matrix (Cohen's kappa) for Judge A, Judge B and the human labels, if available

Usage: <python> scripts/make_figures.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "figures"
LABEL = {"tinyfish": "TinyFish", "linkup_fast": "Linkup fast", "exa_lite": "Exa lite",
         "tavily_advanced": "Tavily advanced", "firecrawl": "Firecrawl", "model_only": "No search"}
BLUE, ORANGE, GREY = "#2457c5", "#d9822b", "#9a9a94"


def load(name: str) -> dict:
    return json.loads((ROOT / "results/hard" / name / "summary.json").read_text(encoding="utf-8"))


def accuracy(p1: dict, rp: dict) -> None:
    names = [k for k in LABEL if k in rp["endpoints"]]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for off, summ, colour, tag in ((-0.18, p1, GREY, f"Pilot 1, headline facts (n={p1['n']})"),
                                   (0.18, rp, BLUE, f"Re-pilot, detail questions (n={rp['n']})")):
        xs, ys, lo, hi = [], [], [], []
        for i, k in enumerate(names):
            if k in summ["endpoints"]:
                e = summ["endpoints"][k]
                xs.append(i + off)
                ys.append(100 * e["accuracy"])
                lo.append(100 * (e["accuracy"] - e["ci95"][0]))
                hi.append(100 * (e["ci95"][1] - e["accuracy"]))
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="o", color=colour, capsize=4, label=tag, markersize=7)
    ax.set_xticks(range(len(names)), [LABEL[k] for k in names], rotation=0, fontsize=9)
    ax.set_ylabel("Accuracy (%), 95% bootstrap CI")
    ax.set_ylim(-5, 105)
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="lower left", fontsize=9)
    ax.set_title("Both pilots sit at the ceiling; only Firecrawl drops below it", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "fig_accuracy.png", dpi=160)
    plt.close(fig)


def snippets(rp: dict) -> None:
    names = [k for k in LABEL if k in rp["endpoints"] and k != "model_only"]
    n = rp["n"]
    g = [100 * rp["endpoints"][k]["gold_in_snippets"] / n for k in names]
    a = [100 * rp["endpoints"][k]["accuracy"] for k in names]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    x = range(len(names))
    ax.bar([i - 0.2 for i in x], g, 0.4, color=ORANGE, label="Answer appears in the 10 snippets")
    ax.bar([i + 0.2 for i in x], a, 0.4, color=BLUE, label="Extracted answer judged correct (Judge A)")
    short = {"tinyfish": "search snippet", "linkup_fast": "page extract", "exa_lite": "query highlights",
             "tavily_advanced": "content extract", "firecrawl": "page description"}
    ax.set_xticks(list(x), [f"{LABEL[k]}\n({short[k]})" for k in names], fontsize=9)
    ax.set_ylabel(f"% of {n} re-pilot questions")
    ax.set_ylim(0, 100)
    ax.grid(axis="y", alpha=0.3)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=2)
    ax.set_title("Re-pilot: whether the detail reaches the snippets, by snippet style", fontsize=11)
    fig.tight_layout()
    fig.savefig(FIG / "fig_snippets.png", dpi=160)
    plt.close(fig)


def judges(path: Path) -> None:
    if not path.exists():
        print("no judge agreement file; skipping fig_judges.png")
        return
    k = json.loads(path.read_text(encoding="utf-8"))
    raters = k["raters"]
    m = k["kappa"]
    fig, ax = plt.subplots(figsize=(4.8, 4.4))
    ax.imshow(m, vmin=0, vmax=1, cmap="Blues")
    for i in range(len(raters)):
        for j in range(len(raters)):
            ax.text(j, i, f"{m[i][j]:.2f}\nn={k['n'][i][j]}", ha="center", va="center", fontsize=9,
                    color="white" if m[i][j] > 0.6 else "black")
    ax.set_xticks(range(len(raters)), raters)
    ax.set_yticks(range(len(raters)), raters)
    ax.set_title("Judge agreement (Cohen's kappa)", fontsize=11)
    ab = k["ab_all_items"]
    fig.text(0.5, 0.01, f"Human labels on {k['n'][0][0]} sampled items; A vs B on all {ab['n']} items: "
             f"{ab['agree']}/{ab['n']} agree", ha="center", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "fig_judges.png", dpi=160)
    plt.close(fig)


def main() -> int:
    FIG.mkdir(exist_ok=True)
    p1, rp = load("pilot"), load("repilot")
    accuracy(p1, rp)
    snippets(rp)
    judges(ROOT / "results/hard/repilot/judge_agreement.json")
    print("figures:", sorted(p.name for p in FIG.glob("*.png")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
