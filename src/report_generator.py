import os
from datetime import datetime, timezone
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def _write_url_charts(result: dict, report_dir: str, stamp: str) -> list[tuple[str, str]]:
    """Generate the 3 URL-specific PNG charts and return (filename, explanation) pairs."""
    url = result["target_url"]
    slee = result["layers"]["SLEE"]
    present_cnt = len(slee["present_headers"])
    missing_cnt = len(slee["missing_headers"])
    total_cnt = present_cnt + missing_cnt
    lat_ms = float(result["latency_ms"])
    charts: list[tuple[str, str]] = []

    # 1. 5-Layer Target Check Score
    c1 = f"1_five_layer_scores_{stamp}.png"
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
    charts.append((
        c1,
        f"Shows how `{url}` scored across the 5 DRIFTLOCK layers: IBSM (`{l_scores[0]}/5`), "
        f"PIASL (`{l_scores[1]}/5`), QQFSV (`{l_scores[2]}/5`), SLEE (`{l_scores[3]}/5` based on "
        f"{present_cnt}/{total_cnt} core security headers), and CARS (`{l_scores[4]}/5`)."
    ))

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
    charts.append((
        c2,
        f"For `{url}`, **{present_cnt}** of 5 core HTTP security headers are present "
        f"({', '.join(slee['present_headers']) or 'None'}) and **{missing_cnt}** are missing "
        f"({', '.join(slee['missing_headers']) or 'None'}). "
        "**Why this graph matters:** HTTP security headers are the browser's first line of defense against "
        "clickjacking, MIME-sniffing, downgrade attacks, and XSS—showing exactly which protections are active or missing."
    ))

    # 3. Latency & Operational Overhead
    c3 = f"3_latency_overhead_{stamp}.png"
    fig, ax = plt.subplots(figsize=(7.0, 3.8), dpi=200)
    bars = ax.bar(["Observed Target\nLatency (ms)", "QQFSV Plausibility\nLimit (ms)"], [lat_ms, 15000.0], color=["#2563eb", "#64748b"])
    ax.set_title(f"3. Response Latency vs. QQFSV Limit | Target: {url}", fontsize=10)
    ax.set_yscale("log")
    for b, v in zip(bars, [lat_ms, 15000.0]):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.15, f"{v:.1f} ms", ha="center", va="bottom", fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(report_dir, c3), dpi=200)
    plt.close(fig)
    verdict = "within normal plausibility bounds" if result["layers"]["QQFSV"].get("admitted") else "flagged/quarantined"
    charts.append((
        c3,
        f"`{url}` responded in **{lat_ms:.2f} ms** (HTTP {result['status_code']}, {result['transport']}), "
        f"which is **{verdict}** compared to QQFSV's 15,000 ms temporal plausibility limit. "
        "**Why this graph matters:** Abnormal response latency or timeouts can indicate DoS conditions, "
        "upstream degradation, or tampering in automated telemetry pipelines."
    ))

    return charts


def write_report(result: dict, out_dir: str = "reports") -> tuple[str, str]:
    base_dir = out_dir.strip().strip('"').strip("'") or "reports"
    target_dir = os.path.join(base_dir, "DRIFT_LOCK report")
    os.makedirs(target_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = os.path.join(target_dir, f"driftlock_report_{stamp}.md")

    charts = _write_url_charts(result, target_dir, stamp)

    slee = result["layers"]["SLEE"]
    ibsm = result["layers"]["IBSM"]
    lines = [
        "# DRIFTLOCK Website Investigation Report",
        "",
        f"**Tested URL:** {result['target_url']}",
        f"**Timestamp (UTC):** {result['timestamp_utc']}",
        f"**Reachable:** {result['reachable']} (HTTP {result['status_code']}, {result['transport']})",
        f"**Response Latency:** {result['latency_ms']} ms",
        f"**IBSM Snapshot SHA-256:** `{ibsm['sha256']}`",
        "",
        "## 5-Layer DRIFTLOCK Overlay Summary",
    ]
    for name, info in result["layers"].items():
        lines.append(f"- **{name}:** {info['status']}")

    lines.extend([
        "",
        "### How to Read the 0–5 Layer Scores",
        "- **(0/5):** Check failed or could not be verified (e.g., 0/5 security headers present, or missing cryptographic/snapshot proof).",
        "- **(1/5):** Minimal pass (e.g., 1/5 security headers present, or QQFSV flagged/quarantined the target due to timeout/unreachability).",
        "- **(2/5):** Weak posture (2/5 core security headers present; 3 missing).",
        "- **(3/5):** Moderate posture (3/5 core security headers present; 2 missing).",
        "- **(4/5):** Strong posture (4/5 core security headers present; 1 missing).",
        "- **(5/5):** Full pass (all 5/5 core security headers present, or full cryptographic/snapshot/quarantine/checkpoint verification).",
    ])

    lines.extend(["", "## Visual Analysis (URL-Specific Graphs)"])
    for idx, (fname, explanation) in enumerate(charts, start=1):
        lines.extend([
            "",
            f"### Graph {idx}: `{fname}`",
            f"![{fname}]({fname})",
            "",
            f"**What this means for `{result['target_url']}`:** {explanation}",
        ])

    lines.extend(["", "## Scope Note", result["scope_note"]])

    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("\n".join(lines) + "\n")

    return md_path, ""
