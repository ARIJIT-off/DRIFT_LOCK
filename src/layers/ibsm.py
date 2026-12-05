"""Layer 1: Immutable Baseline Snapshot Module (IBSM).

Provides SHA-256 baseline snapshotting, 47-metric two-sample KS tests with
Benjamini-Hochberg or Holm-Bonferroni multiple-testing correction, and a fast
EWMA/CUSUM streaming monitor for sub-48h drift detection.
"""

import hashlib
import json
import numpy as np
from scipy.stats import ks_2samp


def create_snapshot(payload: dict) -> dict:
    """Create a SHA-256 snapshot digest for passive inspection or baseline state."""
    serialized = json.dumps(payload, sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(serialized).hexdigest()
    return {
        "sha256": digest,
        "windows_supported": ["48h", "30d", "90d"],
        "status": "snapshot_hashed_ready",
    }


def benjamini_hochberg(pvals: list[float] | np.ndarray, alpha: float = 0.01) -> np.ndarray:
    """Apply Benjamini-Hochberg FDR correction across multiple hypothesis tests."""
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order]
    thresholds = (np.arange(1, n + 1) / n) * alpha
    passed = ranked <= thresholds
    rejected = np.zeros(n, dtype=bool)
    if np.any(passed):
        max_k = int(np.max(np.where(passed)[0]))
        rejected[order[: max_k + 1]] = True
    return rejected


def holm_bonferroni(pvals: list[float] | np.ndarray, alpha: float = 0.01) -> np.ndarray:
    """Apply Holm-Bonferroni FWER correction across multiple hypothesis tests."""
    p = np.asarray(pvals, dtype=float)
    n = len(p)
    order = np.argsort(p)
    ranked = p[order]
    rejected = np.zeros(n, dtype=bool)
    for i, pv in enumerate(ranked):
        if pv <= alpha / (n - i):
            rejected[order[i]] = True
        else:
            break
    return rejected


class IBSMMonitor:
    """47-metric KS + EWMA/CUSUM streaming drift monitor with immutable ledger."""

    def __init__(
        self,
        n_metrics: int = 47,
        alpha: float = 0.01,
        correction: str = "bh",
        ewma_lambda: float = 0.25,
        cusum_k: float = 0.25,
        cusum_h: float = 4.0,
    ):
        self.n_metrics = n_metrics
        self.alpha = alpha
        self.correction = correction
        self.ewma_lambda = ewma_lambda
        self.cusum_k = cusum_k
        self.cusum_h = cusum_h
        self.ewma = np.zeros(n_metrics)
        self.cusum_pos = np.zeros(n_metrics)
        self.cusum_neg = np.zeros(n_metrics)
        self.ledger: list[dict] = []

    def record_snapshot(self, hour: int, baseline: np.ndarray) -> str:
        """Hash and append a baseline snapshot to the isolated ledger."""
        digest = hashlib.sha256(baseline.tobytes()).hexdigest()
        self.ledger.append({"hour": hour, "sha256": digest})
        return digest

    def update_stream(self, x_batch: np.ndarray, baseline: np.ndarray) -> dict:
        """Update EWMA and two-sided CUSUM statistics for sub-48h detection."""
        step_mean = x_batch.mean(axis=0)
        self.ewma = self.ewma_lambda * step_mean + (1.0 - self.ewma_lambda) * self.ewma
        diff = step_mean - baseline
        self.cusum_pos = np.maximum(0.0, self.cusum_pos + diff - self.cusum_k)
        self.cusum_neg = np.maximum(0.0, self.cusum_neg - diff - self.cusum_k)
        ewma_score = float(np.max(np.abs(self.ewma - baseline)))
        cusum_score = float(np.max(np.maximum(self.cusum_pos, self.cusum_neg)))
        return {
            "ewma_score": ewma_score,
            "cusum_score": cusum_score,
            "cusum_alert": cusum_score > self.cusum_h,
        }

    def ks_check(self, ref_window: np.ndarray, current_window: np.ndarray) -> dict:
        """Run 47-metric two-sample KS tests with multiple-testing correction."""
        pvals = [
            float(ks_2samp(ref_window[:, j], current_window[:, j]).pvalue)
            for j in range(self.n_metrics)
        ]
        if self.correction == "holm":
            rejected = holm_bonferroni(pvals, alpha=self.alpha)
        else:
            rejected = benjamini_hochberg(pvals, alpha=self.alpha)
        return {
            "drift_alert": bool(np.any(rejected)),
            "rejected_count": int(np.sum(rejected)),
            "correction": self.correction,
            "alpha": self.alpha,
        }
