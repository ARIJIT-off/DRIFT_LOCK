# DRIFTLOCK — Reproducibility & Reviewer-Response Notes

## 1. Threat Assumptions & Trust Anchors
- **Clean-Anchor Assumption:** The initial 90-day reference baseline is assumed clean prior to the simulated Slow Baseline Drift Attack (SBDA) onset.
- **Protected Trust Anchors:** The external SHA-256 audit ledger, internal Certificate Authority (CA), and Ed25519 signing keys are assumed isolated from compromised endpoint agents.
- **Simulation Scope:** All metrics in `logs/per_run_metrics.csv` and `logs/summary_30runs.json` are synthetic discrete-event simulation outputs (500 endpoints, 12 agents, 168 hours, seeds `100..129`) and do not represent live production SOC guarantees.

## 2. Multiple-Testing Correction (IBSM)
- Unadjusted 47-metric two-sample KS tests at $\alpha = 0.01$ inflate the family-wise false-alarm probability to $1 - (1 - 0.01)^{47} \approx 0.376$ under independence.
- `src/layers/ibsm.py` implements **Benjamini–Hochberg** (FDR control, default) and **Holm–Bonferroni** (FWER control) at $\alpha = 0.01$.
- Sub-48h detection latency is handled by a separate **EWMA/CUSUM streaming monitor** (`IBSMMonitor.update_stream`), decoupled from the 48-hour durable snapshot cadence.

## 3. Cryptographic Authentication (PIASL)
- `src/layers/piasl.py` uses **Ed25519** asymmetric signatures via `cryptography` with an internal CA (`InternalCA`), rather than conflating PKI with symmetric HMAC-SHA-256.
- Every message carries `sender_id`, `recipient_id`, `msg_id`, `seq_no`, `timestamp`, `msg_type`, and `payload_hash`; replays, out-of-sequence packets, and timestamp skews are logged as `TRUST-VIOLATION`.

## 4. Rollback Preconditions (CARS)
- Checkpoints are saved every **6 hours** with SHA-256 integrity digests (`CARSController.save_checkpoint`).
- Rollback maintains an estimated compromise interval $[t_s, t_e]$ and selects the latest verified checkpoint at or before $t_s - 24\text{h}$.
- If onset uncertainty ($t_e - t_s$) exceeds `max_uncertainty_h` (default `36h`), automatic rollback is suspended (`suspended_high_uncertainty`) pending human authorization.
- After rollback, `CARSController` enforces **72 hours** of strict `QQFSV` validation (`strict_qqfsv_until_h`).

## 5. Reproducing Experiment Outputs
```powershell
.\.venv\Scripts\python.exe -m src.simulation.run_experiment
.\.venv\Scripts\python.exe scripts\make_charts.py
```
Configuration parameters and all 47 metric definitions are stored in `configs/sim_default.json` and `configs/feature_schema_47.json`.
