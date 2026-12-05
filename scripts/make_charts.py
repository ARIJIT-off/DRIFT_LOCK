"""Generate 400 DPI charts directly from logs/per_run_metrics.csv and logs/summary_30runs.json."""

import json
import os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main() -> None:
    os.makedirs("graphical results", exist_ok=True)
    df = pd.read_csv("logs/per_run_metrics.csv")
    with open("logs/summary_30runs.json", "r", encoding="utf-8") as f:
        summary = json.load(f)

    modes = ["driftlock", "unprotected_adaptive", "auth_no_quarantine"]
    mode_labels = {
        "driftlock": "DRIFTLOCK (5-Layer)",
        "unprotected_adaptive": "Unprotected Adaptive",
        "auth_no_quarantine": "Auth Only (No Quarantine)",
    }
    colors = {
        "driftlock": "#15803d",
        "unprotected_adaptive": "#64748b",
        "auth_no_quarantine": "#2563eb",
    }

    # 1. Per-Seed Detection Accuracy from logs/per_run_metrics.csv
    fig, ax = plt.subplots(figsize=(9.0, 4.5), dpi=300)
    for mode in modes:
        sub = df[df["mode"] == mode].sort_values("seed")
        ax.plot(
            sub["seed"],
            sub["accuracy"],
            marker="o",
            markersize=3.5,
            linewidth=1.6,
            color=colors[mode],
            label=mode_labels[mode],
        )

    ax.set_title("Per-Seed Detection Accuracy Across 30 Runs (from logs/per_run_metrics.csv)")
    ax.set_xlabel("Random Seed")
    ax.set_ylabel("Detection Accuracy (%)")
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend(loc="best", frameon=True)
    plt.tight_layout()
    plt.savefig("graphical results/fig1_accuracy_168h_400dpi.png", dpi=400)
    plt.close(fig)

    # 2. Multi-Panel Summary from logs/summary_30runs.json
    labels = [mode_labels[m] for m in modes]
    acc_vals = [summary["modes"][m]["accuracy_mean"] for m in modes]
    fpr_vals = [summary["modes"][m]["fpr_mean"] for m in modes]
    mtd_vals = [summary["modes"][m]["mtd_h_mean"] for m in modes]
    bar_colors = [colors[m] for m in modes]

    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.2), dpi=300)
    panels = [
        ("Mean Accuracy (%)", acc_vals, "%"),
        ("Mean False Positive Rate (%)", fpr_vals, "%"),
        ("Mean Time to Detection (h)", mtd_vals, "h"),
    ]
    for ax, (title, vals, unit) in zip(axes, panels):
        bars = ax.bar(labels, vals, color=bar_colors)
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=15)
        ax.set_ylim(0, max(vals) * 1.18 if max(vals) > 0 else 10)
        for bar, v in zip(bars, vals):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + (max(vals) * 0.02 if max(vals) > 0 else 0.2),
                f"{v:.2f}{unit}",
                ha="center",
                va="bottom",
                fontsize=8,
            )

    fig.suptitle("DRIFTLOCK 30-Run Simulation Summary (from logs/summary_30runs.json)", y=1.02)
    plt.tight_layout()
    plt.savefig("graphical results/fig2_table5_1_summary_400dpi.png", dpi=400, bbox_inches="tight")
    plt.close(fig)
    print("Real-data charts saved to graphical results/")


if __name__ == "__main__":
    main()
