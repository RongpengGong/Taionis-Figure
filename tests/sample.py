"""Illustrative reference using synthetic observations distinct from data.csv."""

import matplotlib

matplotlib.use("Agg")
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

folder = Path(__file__).resolve().parents[1] / "examples"
fig, axs = plt.subplots(1, 2, figsize=(7.24, 3.43), layout="constrained")
for i, ax in enumerate(axs):
    ax.spines[["top", "right"]].set_visible(False)
    ax.set_title(
        ["A   Change across visits", "B   Observation counts"][i],
        loc="left",
        fontsize=11,
        fontweight="bold",
        pad=10,
    )
    ax.set_xlabel("Visit")
    ax.set_ylabel(["Score", "Count"][i])
    x = np.arange(1, 6)
    for j, c in enumerate(["#167C87", "#C45037"]):
        y = np.array([2, 4, 7, 9, 10]) + (j * 4)
        label = ["Site 1", "Site 2"][j]
        if i:
            ax.bar(x + (j - 0.5) * 0.37, y[::-1], color=c, width=0.34, label=label)
        else:
            ax.plot(x, y, color=c, marker="os"[j], lw=2, label=label)
    ax.set_xticks(x)
    ax.legend(frameon=False, fontsize=8)
fig.savefig(folder / "reference.png", dpi=180)
