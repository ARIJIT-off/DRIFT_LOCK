"""Run layer ablation and SLEE latency benchmarks, saving JSON summaries to logs/."""

import json
import os
import numpy as np

from src.layers.slee import SLEEEngine
from src.simulation.sim_engine import SimConfig, run_single_seed


def main() -> None:
    os.makedirs("logs", exist_ok=True)
    cfg = SimConfig(dataset_path="data/cic_ids2017_sample.csv")

    # 1. Ablation summary across modes
    ablation = {}
    for mode in ["driftlock", "auth_no_quarantine", "unprotected_adaptive"]:
        res = run_single_seed(100, cfg, mode=mode)
        ablation[mode] = {
            "accuracy": res["accuracy"],
            "f1": res["f1"],
            "fpr": res["fpr"],
            "mtd_h": res["mtd_h"],
            "detected": res["detected"],
        }

    with open("logs/ablation_summary.json", "w", encoding="utf-8") as f:
        json.dump(ablation, f, indent=2)

    # 2. SLEE explanation latency (100 high-impact actions)
    rng = np.random.default_rng(100)
    slee = SLEEEngine()
    baseline = np.zeros(47)
    for i in range(100):
        slee.explain_high_impact_action(f"act_{i}", rng.normal(0, 1, 47), baseline)

    latency = {"slee": slee.latency_summary(), "qqfsv_quarantine_sec": 90}
    with open("logs/latency_summary.json", "w", encoding="utf-8") as f:
        json.dump(latency, f, indent=2)

    print("Ablation:", json.dumps(ablation, indent=2))
    print("Latency:", json.dumps(latency, indent=2))


if __name__ == "__main__":
    main()
