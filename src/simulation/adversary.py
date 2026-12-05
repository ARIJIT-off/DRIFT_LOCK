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
