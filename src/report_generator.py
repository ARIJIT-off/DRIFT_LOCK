import json
import os
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def _load_sim_data() -> tuple[pd.DataFrame | None, dict | None]:
    if not os.path.exists("logs/per_run_metrics.csv") or not os.path.exists("logs/summary_30runs.json"):
        from src.simulation.run_experiment import run_all
        run_all()
    df = pd.read_csv("logs/per_run_metrics.csv")
    with open("logs/summary_30runs.json", "r", encoding="utf-8") as f:
        summary = json.load(f)
    return df, summary


def _write_all_charts(result: dict, report_dir: str, stamp: str) -> list[str]:
    """Generate all 6 PNG charts in report_dir with the target URL in every title."""
    url = result["target_url"]
    slee = result["layers"]["SLEE"]
    df, summary = _load_sim_data()
    chart_files: list[str] = []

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

    # 1. Per-Seed Detection Accuracy
    c1 = f"1_accuracy_trajectory_{stamp}.png"
    fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=200)
    if df is not None:
        for m in modes:
            sub = df[df["mode"] == m].sort_values("seed")
            ax.plot(sub["seed"], sub["accuracy"], marker="o", markersize=3, label=mode_labels[m], color=colors[m])
        ax.set_xlabel("Random Seed")
        ax.set_ylabel("Detection Accuracy (%)")
        ax.legend(loc="best", fontsize=8)
    else:
        ax.text(0.5, 0.5, "Run simulation to populate logs/per_run_metrics.csv", ha="center", va="center")
    ax.set_title(f"1. Detection Accuracy | Target: {url}", fontsize=10)
    ax.grid(True, linestyle="--", alpha=0.35)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c1), dpi=200)
    plt.close(fig)
    chart_files.append(c1)

    # 2. FPR & MTD Comparison
    c2 = f"2_fpr_mtd_summary_{stamp}.png"
    fig, axes = plt.subplots(1, 2, figsize=(9.5, 4.0), dpi=200)
    if summary is not None:
        labels = [mode_labels[m] for m in modes]
        fpr_vals = [summary["modes"][m]["fpr_mean"] for m in modes]
        mtd_vals = [summary["modes"][m]["mtd_h_mean"] for m in modes]
        bar_colors = [colors[m] for m in modes]
        for ax, vals, title, unit in [
            (axes[0], fpr_vals, "Mean FPR (%)", "%"),
            (axes[1], mtd_vals, "Mean Time to Detection (h)", "h"),
        ]:
            bars = ax.bar(labels, vals, color=bar_colors)
            ax.set_title(title)
            ax.tick_params(axis="x", rotation=15)
            ax.set_ylim(0, max(vals) * 1.2 if max(vals) > 0 else 10)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.5, f"{v:.1f}{unit}", ha="center", va="bottom", fontsize=8)
    fig.suptitle(f"2. FPR & MTD Summary | Target: {url}", fontsize=10)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c2), dpi=200, bbox_inches="tight")
    plt.close(fig)
    chart_files.append(c2)

    # 3. 5-Layer Target Check Score
    c3 = f"3_five_layer_scores_{stamp}.png"
    present_cnt = len(slee["present_headers"])
    total_cnt = present_cnt + len(slee["missing_headers"])
    l_names = ["IBSM", "PIASL", "QQFSV", "SLEE", "CARS"]
    l_scores = [
        5.0 if result["layers"]["IBSM"].get("sha256") else 0.0,
        5.0 if result["layers"]["PIASL"].get("verified") else 0.0,
        5.0 if result["layers"]["QQFSV"].get("admitted") else 1.0,
        round((present_cnt / max(1, total_cnt)) * 5.0, 2),
        5.0 if result["layers"]["CARS"].get("anchor_hash") else 0.0,
    ]
    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=200)
    bars = ax.bar(l_names, l_scores, color=["#15803d", "#15803d", "#15803d", "#ca8a04", "#15803d"])
    ax.set_title(f"3. DRIFTLOCK 5-Layer Check Score (0-5) | Target: {url}", fontsize=10)
    ax.set_ylim(0, 5.8)
    for b, v in zip(bars, l_scores):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.12, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c3), dpi=200)
    plt.close(fig)
    chart_files.append(c3)

    # 4. Per-Header Security Breakdown
    c4 = f"4_security_headers_{stamp}.png"
    present_set = set(slee["present_headers"])
    h_map = [
        ("HSTS", "strict-transport-security"),
        ("CSP", "content-security-policy"),
        ("X-Frame", "x-frame-options"),
        ("X-Content", "x-content-type-options"),
        ("Referrer", "referrer-policy"),
    ]
    h_labels = [s for s, _ in h_map]
    h_vals = [1 if f in present_set else 0 for _, f in h_map]
    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=200)
    bars = ax.bar(h_labels, h_vals, color=["#15803d" if v == 1 else "#dc2626" for v in h_vals])
    ax.set_title(f"4. Core Security Headers | Target: {url}", fontsize=10)
    ax.set_ylim(0, 1.3)
    ax.set_yticks([0, 1])
    for b, v in zip(bars, h_vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.05, "Present" if v == 1 else "Missing", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c4), dpi=200)
    plt.close(fig)
    chart_files.append(c4)

    # 5. Latency & Operational Overhead
    c5 = f"5_latency_overhead_{stamp}.png"
    fig, ax = plt.subplots(figsize=(7.0, 3.8), dpi=200)
    lat_ms = float(result["latency_ms"])
    bars = ax.bar(["Observed Target\nLatency (ms)", "QQFSV Plausibility\nLimit (ms)"], [lat_ms, 15000.0], color=["#2563eb", "#64748b"])
    ax.set_title(f"5. Response Latency vs. QQFSV Limit | Target: {url}", fontsize=10)
    ax.set_yscale("log")
    for b, v in zip(bars, [lat_ms, 15000.0]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.15, f"{v:.1f} ms", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c5), dpi=200)
    plt.close(fig)
    chart_files.append(c5)

    # 6. Precision, Recall, F1 (Class-Imbalance Evaluation)
    c6 = f"6_precision_recall_f1_{stamp}.png"
    fig, ax = plt.subplots(figsize=(8.5, 4.2), dpi=200)
    if summary is not None:
        x = range(len(modes))
        w = 0.25
        prec = [summary["modes"][m]["precision_mean"] for m in modes]
        rec = [summary["modes"][m]["recall_mean"] for m in modes]
        f1 = [summary["modes"][m]["f1_mean"] for m in modes]
        ax.bar([i - w for i in x], prec, width=w, label="Precision (%)", color="#2563eb")
        ax.bar(x, rec, width=w, label="Recall (%)", color="#15803d")
        ax.bar([i + w for i in x], f1, width=w, label="F1-Score (%)", color="#ca8a04")
        ax.set_xticks(list(x))
        ax.set_xticklabels([mode_labels[m] for m in modes], rotation=12)
        ax.set_ylim(0, 105)
        ax.legend(loc="best", fontsize=8)
    ax.set_title(f"6. Precision, Recall & F1 (Imbalanced SBDA) | Target: {url}", fontsize=10)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c6), dpi=200)
    plt.close(fig)
    chart_files.append(c6)

    return chart_files


def write_report(result: dict, out_dir: str = "reports") -> tuple[str, str]:
    base_dir = out_dir.strip().strip('"').strip("'") or "reports"
    target_dir = os.path.join(base_dir, "DRIFT_LOCK report")
    os.makedirs(target_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = os.path.join(target_dir, f"driftlock_report_{stamp}.md")
    json_path = os.path.join(target_dir, f"driftlock_report_{stamp}.json")

    chart_files = _write_all_charts(result, target_dir, stamp)

    with open(json_path, "w", encoding="utf-8") as jf:
        json.dump(result, jf, indent=2)

    slee = result["layers"]["SLEE"]
    ibsm = result["layers"]["IBSM"]
    lines = [
        "# DRIFTLOCK Investigation Report",
        "",
        f"- **Timestamp (UTC):** {result['timestamp_utc']}",
        f"- **Target URL:** {result['target_url']}",
        f"- **Reachable:** {result['reachable']} (Status: {result['status_code']}, {result['transport']})",
        f"- **Latency:** {result['latency_ms']} ms",
        f"- **IBSM SHA-256:** `{ibsm['sha256']}`",
        f"- **Present Headers:** {', '.join(slee['present_headers']) or 'None'}",
        f"- **Missing Headers:** {', '.join(slee['missing_headers']) or 'None'}",
        "",
        "## 5-Layer Overlay Summary",
    ]
    for name, info in result["layers"].items():
        lines.append(f"- **{name}:** {info['status']}")

    lines.extend(["", "## Visual Summary (6 Charts)"])
    for cf in chart_files:
        lines.append(f"![{cf}]({cf})")

    lines.extend(["", "## Scope Note", result["scope_note"]])

    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("\n".join(lines) + "\n")

    return md_path, json_path
