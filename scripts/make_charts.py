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

    # 1. Multi-Panel Summary from logs/summary_30runs.json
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

    # 3. Precision, Recall & F1 (from logs/summary_30runs.json)
    fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=300)
    x = range(len(modes))
    w = 0.25
    prec = [summary["modes"][m]["precision_mean"] for m in modes]
    rec = [summary["modes"][m]["recall_mean"] for m in modes]
    f1 = [summary["modes"][m]["f1_mean"] for m in modes]
    b1 = ax.bar([i - w for i in x], prec, width=w, label="Precision (%)", color="#2563eb")
    b2 = ax.bar(x, rec, width=w, label="Recall (%)", color="#15803d")
    b3 = ax.bar([i + w for i in x], f1, width=w, label="F1-Score (%)", color="#ca8a04")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels, rotation=12)
    ax.set_ylim(98.5, 99.7)
    for bars in (b1, b2, b3):
        for bar in bars:
            v = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.02, f"{v:.2f}%", ha="center", va="bottom", fontsize=7)
    ax.set_title("Precision, Recall & F1-Score (from logs/summary_30runs.json)")
    ax.legend(loc="lower right", fontsize=8)
    plt.tight_layout()
    plt.savefig("graphical results/fig3_precision_recall_f1_400dpi.png", dpi=400)
    plt.close(fig)

    # 4. SLEE Explanation Latency (from logs/latency_summary.json)
    if os.path.exists("logs/latency_summary.json"):
        with open("logs/latency_summary.json", "r", encoding="utf-8") as lf:
            lat = json.load(lf)
        fig, ax = plt.subplots(figsize=(6.5, 4.0), dpi=300)
        l_labels = ["Median Latency (ms)", "p95 Latency (ms)"]
        l_vals = [lat["slee"]["median_ms"], lat["slee"]["p95_ms"]]
        bars = ax.bar(l_labels, l_vals, color=["#15803d", "#ca8a04"])
        ax.set_title("SLEE Explanation Latency (100 High-Impact Actions)")
        ax.set_ylim(0, max(l_vals) * 1.25 if max(l_vals) > 0 else 1.0)
        for b, v in zip(bars, l_vals):
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + (max(l_vals) * 0.03), f"{v:.4f} ms", ha="center", va="bottom", fontsize=8)
        plt.tight_layout()
        plt.savefig("graphical results/fig4_slee_latency_400dpi.png", dpi=400)
        plt.close(fig)

    print("Real-data charts saved to graphical results/")


if __name__ == "__main__":
    main()
