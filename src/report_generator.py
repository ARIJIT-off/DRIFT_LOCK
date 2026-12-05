import json
import os
from datetime import datetime, timezone

def write_report(result: dict, out_dir: str = "reports") -> tuple[str, str]:
    target_dir = out_dir.strip().strip('"').strip("'") or "reports"
    os.makedirs(target_dir, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    md_path = os.path.join(target_dir, f"driftlock_report_{stamp}.md")
    json_path = os.path.join(target_dir, f"driftlock_report_{stamp}.json")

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
    lines.extend(["", "## Scope Note", result["scope_note"]])

    with open(md_path, "w", encoding="utf-8") as mf:
        mf.write("\n".join(lines) + "\n")

    return md_path, json_path
