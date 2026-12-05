import json
import os
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _write_url_charts(result: dict, report_dir: str, stamp: str) -> list[str]:
    """Generate the 3 URL-specific PNG charts in report_dir with the target URL in every title."""
    url = result["target_url"]
    slee = result["layers"]["SLEE"]
    chart_files: list[str] = []

    # 1. 5-Layer Target Check Score
    c1 = f"1_five_layer_scores_{stamp}.png"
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
    ax.set_title(f"1. DRIFTLOCK 5-Layer Check Score (0-5) | Target: {url}", fontsize=10)
    ax.set_ylim(0, 5.8)
    for b, v in zip(bars, l_scores):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.12, f"{v:.1f}", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c1), dpi=200)
    plt.close(fig)
    chart_files.append(c1)

    # 2. Per-Header Security Breakdown
    c2 = f"2_security_headers_{stamp}.png"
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
    ax.set_title(f"2. Core Security Headers | Target: {url}", fontsize=10)
    ax.set_ylim(0, 1.3)
    ax.set_yticks([0, 1])
    for b, v in zip(bars, h_vals):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.05, "Present" if v == 1 else "Missing", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c2), dpi=200)
    plt.close(fig)
    chart_files.append(c2)

    # 3. Latency & Operational Overhead
    c3 = f"3_latency_overhead_{stamp}.png"
    fig, ax = plt.subplots(figsize=(7.0, 3.8), dpi=200)
    lat_ms = float(result["latency_ms"])
    bars = ax.bar(["Observed Target\nLatency (ms)", "QQFSV Plausibility\nLimit (ms)"], [lat_ms, 15000.0], color=["#2563eb", "#64748b"])
    ax.set_title(f"3. Response Latency vs. QQFSV Limit | Target: {url}", fontsize=10)
    ax.set_yscale("log")
    for b, v in zip(bars, [lat_ms, 15000.0]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.15, f"{v:.1f} ms", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c3), dpi=200)
    plt.close(fig)
    chart_files.append(c3)

    return chart_files


def write_report(result: dict, out_dir: str = "reports") -> tuple[str, str]:
    base_dir = out_dir.strip().strip('"').strip("'") or "reports"
    target_dir = os.path.join(base_dir, "DRIFT_LOCK report")
    os.makedirs(target_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = os.path.join(target_dir, f"driftlock_report_{stamp}.md")
    json_path = os.path.join(target_dir, f"driftlock_report_{stamp}.json")

    chart_files = _write_url_charts(result, target_dir, stamp)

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

    lines.extend(["", "## Visual Summary (3 URL-Specific Charts)"])
    for cf in chart_files:
        lines.append(f"![{cf}]({cf})")

    lines.extend(["", "## Scope Note", result["scope_note"]])

    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("\n".join(lines) + "\n")

    return md_path, json_path
