"""Generate 400 DPI DRIFTLOCK simulation & design-mapping charts."""

import os
import numpy as np
import matplotlib.pyplot as plt


def main() -> None:
    os.makedirs("charts", exist_ok=True)

    # 1. 168-hour detection accuracy trajectory (Provisional Model Data)
    hours = np.array([0, 6, 12, 24, 48, 72, 96, 120, 144, 168])
    driftlock_acc = np.array([95.0, 94.2, 93.0, 92.0, 91.2, 91.0, 92.0, 93.0, 93.0, 94.0])
    comp_a_acc = np.array([95.0, 88.0, 79.0, 67.0, 52.0, 41.0, 35.0, 30.0, 28.0, 25.0])
    comp_b_acc = np.array([92.0, 85.0, 76.0, 61.0, 49.0, 38.0, 32.0, 28.0, 25.0, 22.0])

    fig, ax = plt.subplots(figsize=(8.5, 4.5), dpi=300)
    ax.plot(hours, comp_a_acc, marker="o", linewidth=1.8, label="Modelled Baseline A (25% at 168h)")
    ax.plot(hours, comp_b_acc, marker="s", linewidth=1.8, label="Modelled Baseline B (22% at 168h)")
    ax.plot(hours, driftlock_acc, marker="^", linewidth=2.2, color="#b91c1c", label="DRIFTLOCK (Simulated, 91-94%)")
    ax.axhline(85.0, linestyle=":", linewidth=1.3, color="#4b5563", label="Acceptable baseline (85%)")
    ax.set_title("Simulated Detection Accuracy Over 168-Hour Campaign (Provisional Model Data)")
    ax.set_xlabel("Attack duration (hours)")
    ax.set_ylabel("Detection accuracy (%)")
    ax.set_xlim(-3, 173)
    ax.set_ylim(0, 105)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="lower left", frameon=True)
    plt.tight_layout()
    plt.savefig("charts/fig1_accuracy_168h_400dpi.png", dpi=400)
    plt.close(fig)

    # 2. Multi-panel summary (FPR %, MTD hours, 17-dim Design Coverage %)
    labels = ["Baseline A", "Baseline B", "Baseline C", "Baseline D", "DRIFTLOCK"]
    fpr_vals = [18.4, 22.1, 19.7, np.nan, 4.2]
    mtd_vals = [41.2, 48.7, 44.1, np.nan, 3.7]
    cov_vals = [20.0, 21.0, 13.0, 15.0, 100.0]

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.2), dpi=300)
    x_pos = np.arange(len(labels))

    bars0 = axes[0].bar(
        x_pos,
        [0.0 if np.isnan(v) else v for v in fpr_vals],
        color=["#64748b", "#64748b", "#64748b", "#cbd5e1", "#15803d"],
    )
    axes[0].set_title("False Positive Rate (%)")
    axes[0].set_xticks(x_pos)
    axes[0].set_xticklabels(labels, rotation=20, ha="right")
    axes[0].set_ylim(0, 26)
    for bar, v in zip(bars0, fpr_vals):
        txt = "n/r" if np.isnan(v) else f"{v:.1f}%"
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.6, txt, ha="center", va="bottom", fontsize=8)

    bars1 = axes[1].bar(
        x_pos,
        [0.0 if np.isnan(v) else v for v in mtd_vals],
        color=["#64748b", "#64748b", "#64748b", "#cbd5e1", "#15803d"],
    )
    axes[1].set_title("Mean Time to Detection (h)")
    axes[1].set_xticks(x_pos)
    axes[1].set_xticklabels(labels, rotation=20, ha="right")
    axes[1].set_ylim(0, 56)
    for bar, v in zip(bars1, mtd_vals):
        txt = "n/r" if np.isnan(v) else f"{v:.1f}h"
        axes[1].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.0, txt, ha="center", va="bottom", fontsize=8)

    bars2 = axes[2].bar(x_pos, cov_vals, color=["#64748b", "#64748b", "#64748b", "#64748b", "#15803d"])
    axes[2].set_title("17-Dim Design Coverage (%)")
    axes[2].set_xticks(x_pos)
    axes[2].set_xticklabels(labels, rotation=20, ha="right")
    axes[2].set_ylim(0, 112)
    for bar, v in zip(bars2, cov_vals):
        axes[2].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 2.0, f"{int(v)}%", ha="center", va="bottom", fontsize=8)

    fig.suptitle("DRIFTLOCK Simulation & Design-Mapping Summary (Provisional Figures)", y=1.02)
    plt.tight_layout()
    plt.savefig("charts/fig2_table5_1_summary_400dpi.png", dpi=400, bbox_inches="tight")
    plt.close(fig)
    print("Charts saved to charts/")


if __name__ == "__main__":
    main()
