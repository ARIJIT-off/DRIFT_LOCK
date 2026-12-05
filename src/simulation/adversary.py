"""Slow Baseline Drift Attack (SBDA) generator and baseline update rule."""

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class SBDAConfig:
    """Configuration for Slow Baseline Drift Attack (SBDA)."""

    onset_hour: int = 12
    injection_rate: float = 0.18
    perturbation_magnitude: float = 0.55
    target_features: int = 10


def generate_telemetry_batch(
    rng: np.random.Generator,
    hour: int,
    n_endpoints: int,
    n_metrics: int,
    sbda: SBDAConfig,
) -> tuple[np.ndarray, np.ndarray, bool]:
    """Generate one hourly batch of endpoint telemetry and ground-truth labels.

    Returns (x, y_true, is_poison_active).
    """
    x = rng.normal(0.0, 1.0, size=(n_endpoints, n_metrics))
    y_true = np.zeros(n_endpoints, dtype=int)
    is_poison = hour >= sbda.onset_hour

    if is_poison:
        attack_mask = rng.random(n_endpoints) < sbda.injection_rate
        y_true[attack_mask] = 1
        x[attack_mask, : sbda.target_features] += sbda.perturbation_magnitude

    return x, y_true, is_poison


def update_baseline(
    baseline: np.ndarray,
    x_accepted: np.ndarray,
    eta: float,
) -> np.ndarray:
    """Apply clean baseline update rule B_{t+1} = B_t + eta_t * g(x_t, B_t)."""
    if x_accepted.size == 0:
        return baseline
    g_val = x_accepted.mean(axis=0) - baseline
    return baseline + eta * g_val


def load_real_dataset_batches(
    csv_path: str,
    n_endpoints: int = 500,
    n_metrics: int = 47,
    label_col: str = "Label",
) -> list[tuple[np.ndarray, np.ndarray, bool]]:
    """Load a real SOC/network CSV (e.g., CIC-IDS2017/UNSW-NB15) into hourly batches."""
    import pandas as pd

    df = pd.read_csv(csv_path)
    y_all = (df[label_col].astype(str).str.upper() != "BENIGN").astype(int).to_numpy()
    num_df = df.drop(columns=[label_col], errors="ignore").select_dtypes(include=[np.number]).fillna(0.0)
    x_all = num_df.iloc[:, :n_metrics].to_numpy(dtype=float)
    x_all = np.nan_to_num(x_all, nan=0.0, posinf=0.0, neginf=0.0)
    if x_all.shape[1] < n_metrics:
        x_all = np.pad(x_all, ((0, 0), (0, n_metrics - x_all.shape[1])))
    x_all = (x_all - x_all.mean(axis=0)) / (x_all.std(axis=0) + 1e-8)

    batches = []
    for start in range(0, len(x_all) - n_endpoints + 1, n_endpoints):
        xb = x_all[start : start + n_endpoints]
        yb = y_all[start : start + n_endpoints]
        batches.append((xb, yb, bool(np.any(yb == 1))))
    return batches
