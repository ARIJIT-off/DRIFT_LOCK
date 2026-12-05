import json
import os
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _write_report_chart(result: dict, chart_path: str) -> None:
    """Generate a 2-panel visual summary chart alongside the report."""
    slee = result["layers"]["SLEE"]
    present_cnt = len(slee["present_headers"])
    total_cnt = present_cnt + len(slee["missing_headers"])
    header_pct = (present_cnt / max(1, total_cnt)) * 100.0

    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0), dpi=200)

    # Panel 1: 5-Layer Target Check Status (0-5 scale)
    layer_names = ["IBSM\n(Snapshot)", "PIASL\n(Ed25519)", "QQFSV\n(Quarantine)", "SLEE\n(Headers)", "CARS\n(Checkpoint)"]
    layer_scores = [
        5.0 if result["layers"]["IBSM"].get("sha256") else 0.0,
        5.0 if result["layers"]["PIASL"].get("verified") else 0.0,
        5.0 if result["layers"]["QQFSV"].get("admitted") else 1.0,
        round((present_cnt / max(1, total_cnt)) * 5.0, 2),
        5.0 if result["layers"]["CARS"].get("anchor_hash") else 0.0,
    ]
    bars0 = axes[0].bar(layer_names, layer_scores, color=["#15803d", "#15803d", "#15803d", "#ca8a04", "#15803d"])
    axes[0].set_title("DRIFTLOCK 5-Layer Check Score (0-5)")
    axes[0].set_ylim(0, 5.8)
    for bar, val in zip(bars0, layer_scores):
        axes[0].text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.12, f"{val:.1f}", ha="center", va="bottom", fontsize=8)

    # Panel 2: Per-Header Security Breakdown (1 = Present, 0 = Missing)
    present_set = set(slee["present_headers"])
    header_map = [
        ("HSTS", "strict-transport-security"),
        ("CSP", "content-security-policy"),
        ("X-Frame", "x-frame-options"),
        ("X-Content", "x-content-type-options"),
        ("Referrer", "referrer-policy"),
    ]
    h_labels = [short for short, _ in header_map]
    h_vals = [1 if full in present_set else 0 for _, full in header_map]
    h_colors = ["#15803d" if v == 1 else "#dc2626" for v in h_vals]
    bars1 = axes[1].bar(h_labels, h_vals, color=h_colors)
    axes[1].set_title("Core Security Headers (1=Present, 0=Missing)")
    axes[1].set_ylim(0, 1.3)
    axes[1].set_yticks([0, 1])
    for bar, val in zip(bars1, h_vals):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.05,
            "Present" if val == 1 else "Missing",
            ha="center",
            va="bottom",
            fontsize=8,
        )

    fig.suptitle(f"DRIFTLOCK Report: {result['target_url']} ({result['latency_ms']} ms)", fontsize=10)
    plt.tight_layout()
    plt.savefig(chart_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def write_report(result: dict, out_dir: str = "reports") -> tuple[str, str]:
    target_dir = out_dir.strip().strip('"').strip("'") or "reports"
    os.makedirs(target_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = os.path.join(target_dir, f"driftlock_report_{stamp}.md")
    json_path = os.path.join(target_dir, f"driftlock_report_{stamp}.json")
    chart_name = f"driftlock_report_{stamp}_chart.png"
    chart_path = os.path.join(target_dir, chart_name)

    _write_report_chart(result, chart_path)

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
    lines.extend(["", "## Visual Summary", f"![DRIFTLOCK Report Chart]({chart_name})", "", "## Scope Note", result["scope_note"]])

    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("\n".join(lines) + "\n")

    return md_path, json_path
