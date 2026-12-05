"""30-seed DRIFTLOCK experiment runner exporting CSV and JSON summaries."""

import json
import os
import pandas as pd

from src.simulation.sim_engine import SimConfig, run_single_seed


def run_all(
    runs: int = 30,
    start_seed: int = 100,
    out_dir: str = "logs",
    dataset_path: str | None = None,
) -> dict:
    """Execute 30-seed simulation for DRIFTLOCK and generic comparator baselines."""
    os.makedirs(out_dir, exist_ok=True)
    if dataset_path is None and os.path.exists("data/cic_ids2017_sample.csv"):
        dataset_path = "data/cic_ids2017_sample.csv"
    cfg = SimConfig(dataset_path=dataset_path)
    modes = ["driftlock", "unprotected_adaptive", "auth_no_quarantine"]

    rows = [
        run_single_seed(start_seed + i, cfg, mode=mode)
        for mode in modes
        for i in range(runs)
    ]

    df = pd.DataFrame(rows)
    csv_path = os.path.join(out_dir, "per_run_metrics.csv")
    df.to_csv(csv_path, index=False)

    summary = {"runs_per_mode": runs, "seed_range": [start_seed, start_seed + runs - 1], "modes": {}}
    for mode in modes:
        sub = df[df["mode"] == mode]
        summary["modes"][mode] = {
            "accuracy_mean": round(float(sub["accuracy"].mean()), 2),
            "accuracy_std": round(float(sub["accuracy"].std()), 2),
            "precision_mean": round(float(sub["precision"].mean()), 2),
            "recall_mean": round(float(sub["recall"].mean()), 2),
            "f1_mean": round(float(sub["f1"].mean()), 2),
            "fpr_mean": round(float(sub["fpr"].mean()), 2),
            "fpr_std": round(float(sub["fpr"].std()), 2),
            "mtd_h_mean": round(float(sub["mtd_h"].mean()), 2),
            "detection_rate_pct": round(float(sub["detected"].mean() * 100), 1),
        }

    json_path = os.path.join(out_dir, "summary_30runs.json")
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    result = run_all()
    print(json.dumps(result, indent=2))
