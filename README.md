# DRIFTLOCK
Modular 5-layer SOC overlay CLI (IBSM, PIASL, QQFSV, SLEE, CARS) with passive checks, deterministic reports, and reproducible CIC-IDS2017 benchmarks.

## Quick Install
irm https://raw.githubusercontent.com/ARIJIT-off/DRIFT_LOCK/main/install.ps1 | iex

## Architecture & File-by-File Mapping

### 1. Five-Layer Defensive Overlay (`src/layers/`)
- [`src/layers/ibsm.py`](src/layers/ibsm.py) (**Layer 1 — IBSM**): Persists SHA-256 baseline snapshots outside mutable agent memory, runs 47-metric two-sample KS tests with Benjamini–Hochberg / Holm–Bonferroni correction ($\alpha = 0.01$), and operates an EWMA/CUSUM streaming monitor for sub-48h drift detection.
- [`src/layers/piasl.py`](src/layers/piasl.py) (**Layer 2 — PIASL**): Implements an internal Certificate Authority (`InternalCA`) with Ed25519 asymmetric signatures (`PIASLGuard`) and sequence/replay/timestamp validation (`TRUST-VIOLATION` logging).
- [`src/layers/qqfsv.py`](src/layers/qqfsv.py) (**Layer 3 — QQFSV**): Holds feedback in a 90s quarantine buffer (`QuarantineQueue`), runs 4-stage validation (schema/provenance, temporal plausibility, cross-endpoint consistency, sequence anomaly), tracks exact counters (`inspected`, `rejected`, `escalated`, `pending`), and provides `LSTMSequenceDetector` with a strict 60/20/20 train/val/test split.
- [`src/layers/slee.py`](src/layers/slee.py) (**Layer 4 — SLEE**): Logs selective feature attributions before high-impact actions (supporting both fast surrogate and `shap`/`lime` explainers), tracks median/p95 latency, and flags `REASONING-DRIFT`.
- [`src/layers/cars.py`](src/layers/cars.py) (**Layer 5 — CARS**): Saves 6h SHA-256 checkpoints, evaluates compromise intervals $[t_s, t_e]$ with a 24h safety margin (suspending auto-rollback if onset uncertainty is too high), and enforces a 72h post-rollback strict `QQFSV` window.

### 2. Reproducible Simulation & Real-Dataset Evaluation (`src/simulation/` & `data/`)
- [`data/cic_ids2017_sample.csv`](data/cic_ids2017_sample.csv): 20,000-flow real `CIC-IDS2017` sample for out-of-the-box reproduction.
- [`src/simulation/adversary.py`](src/simulation/adversary.py): Implements the Slow Baseline Drift Attack ($B_{t+1} = B_t + \eta_t g(x_t, B_t)$) and `load_real_dataset_batches(...)` for real CSVs.
- [`src/simulation/sim_engine.py`](src/simulation/sim_engine.py): 500-endpoint, 12-agent, 168-hour discrete-event engine comparing `DRIFTLOCK` against generic baselines (`unprotected_adaptive`, `auth_no_quarantine`).
- [`src/simulation/run_experiment.py`](src/simulation/run_experiment.py): 30-seed runner (`seed=100..129`) exporting `logs/per_run_metrics.csv` and `logs/summary_30runs.json`.

### 3. Benchmarks, Figures, Configs & Docs (`scripts/`, `configs/`, `docs/`, `graphical results/`)
- [`scripts/make_charts.py`](scripts/make_charts.py) & [`scripts/run_ablation_and_latency.py`](scripts/run_ablation_and_latency.py): Generate 400 DPI empirical figures in `graphical results/` and ablation/latency JSONs in `logs/`.
- [`configs/sim_default.json`](configs/sim_default.json) & [`configs/feature_schema_47.json`](configs/feature_schema_47.json): Full parameter and 47-metric schema definitions.
- [`docs/design_coverage_matrix.md`](docs/design_coverage_matrix.md) & [`docs/reviewer_reproducibility.md`](docs/reviewer_reproducibility.md): 17-dimension design rubric, threat assumptions, multiple-testing notes, and rollback preconditions.

### 4. Interactive CLI & One-Line Installer (`src/`, `install.ps1`)
- [`install.ps1`](install.ps1): Clones the repo, sets up `.venv`, and registers the `DRIFT_LOCK` command.
- [`src/driftlock_cli.py`](src/driftlock_cli.py), [`src/target_inspector.py`](src/target_inspector.py), [`src/report_generator.py`](src/report_generator.py): Interactive `<A>`–`<C>` CLI that inspects a target URL's passive HTTP/TLS/header posture through the 5-layer overlay and exports `.md`, `.json`, and 3 URL-specific PNGs into `DRIFT_LOCK report\`.

### 5. System Workflow Diagram
```mermaid
flowchart TD
    A["PowerShell One-Liner<br/>(irm .../install.ps1 | iex)"] --> B["install.ps1<br/>Clone/Pull Repo, Setup .venv,<br/>Register 'DRIFT_LOCK' Command"]
    B --> C["DRIFT_LOCK CLI<br/>(src/driftlock_cli.py)"]

    C --> D["Option A: Paste Website URL"]
    D --> E["Option B: Target Inspector<br/>(src/target_inspector.py)<br/>Live HTTP/TLS, Headers & Latency"]
    E --> F["5-Layer DRIFTLOCK Overlay<br/>IBSM | PIASL | QQFSV | SLEE | CARS"]

    F --> G["Option C: Report Generator<br/>(src/report_generator.py)"]
    G --> H["Custom Folder / DRIFT_LOCK report/<br/>.md + .json + 3 URL-Specific PNGs"]

    I["Real Dataset<br/>(data/cic_ids2017_sample.csv)<br/>or SBDA Generator (adversary.py)"] --> J["Discrete-Event Engine<br/>(src/simulation/sim_engine.py)<br/>500 Endpoints, 12 Agents, 168h"]
    J --> K["30-Seed Experiment Runner<br/>(src/simulation/run_experiment.py)"]
    K --> L["logs/per_run_metrics.csv<br/>logs/summary_30runs.json"]
    L --> M["scripts/make_charts.py<br/>400 DPI Paper Figures (graphical results/)"]
```

### 6. Live Telemetry Case Study (500 Websites)
- [`TESTS OF DRIFT_LOCK/`](TESTS%20OF%20DRIFT_LOCK/): Contains passive HTTP/TLS, security-header, and 5-layer DRIFTLOCK overlay reports (`.md` + 3 URL-titled `.png` charts each) across **500** curated technology, university, `.in`, and `.gov.in` websites.
