"""Shared figure style for paper assets. Matplotlib only. One colorblind-safe
palette (Okabe-Ito), a fixed color per condition and per model, two-column paper
sizes, no in-image titles, CSV saved beside every figure.
"""
from __future__ import annotations

import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
FIGDIR = PAPER / "figures"

# Okabe-Ito colorblind-safe palette
OKABE = {
    "black": "#000000", "orange": "#E69F00", "skyblue": "#56B4E9",
    "green": "#009E73", "yellow": "#F0E442", "blue": "#0072B2",
    "vermillion": "#D55E00", "purple": "#CC79A7", "grey": "#999999",
}

# fixed color per condition
CONDITION_COLOR = {
    "A_prompt_only": OKABE["vermillion"],
    "B_naive": OKABE["orange"],
    "C_canonical": OKABE["blue"],
    "D_llm_judge": OKABE["green"],
}
CONDITION_LABEL = {
    "A_prompt_only": "A prompt-only",
    "B_naive": "B naive",
    "C_canonical": "C canonical",
    "D_llm_judge": "D LLM judge",
}
# fixed color per model
MODEL_COLOR = {
    "qwen2.5:7b-instruct": OKABE["blue"],
    "llama3.1:8b": OKABE["orange"],
    "qwen2.5:14b-instruct": OKABE["green"],
    "mistral-nemo:12b": OKABE["purple"],
}

SINGLE_COL = 3.3   # inches
FULL_WIDTH = 6.9   # inches


def apply_rc():
    rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "font.size": 8,
        "axes.labelsize": 8,
        "axes.titlesize": 8,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "font.family": "DejaVu Sans",
        "figure.constrained_layout.use": True,
    })


def new_fig(width=SINGLE_COL, height=None):
    apply_rc()
    if height is None:
        height = width * 0.62
    return plt.subplots(figsize=(width, height))


def save(fig, name: str):
    """Save <name>.pdf (vector) and <name>.png (300 dpi) into paper/figures."""
    FIGDIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGDIR / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(FIGDIR / f"{name}.png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def save_csv(name: str, header: list[str], rows: list[list]):
    """Save the plotted data next to the figure."""
    FIGDIR.mkdir(parents=True, exist_ok=True)
    with (FIGDIR / f"{name}.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
