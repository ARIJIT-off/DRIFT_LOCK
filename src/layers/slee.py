"""Layer 4: SHAP/LIME Explainability Engine (SLEE).

Generates selective feature attributions on high-impact actions, tracks
explanation runtime latency (median and p95), and detects REASONING-DRIFT
when feature importance shifts toward unexpected dimensions.
"""

import time
import numpy as np

CORE_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
]


def score_features(headers: dict) -> dict:
    """Score HTTP security header presence for passive target inspection."""
    lower = {k.lower(): v for k, v in headers.items()}
    present = [h for h in CORE_HEADERS if h in lower]
    missing = [h for h in CORE_HEADERS if h not in lower]
    return {
        "present_headers": present,
        "missing_headers": missing,
        "score_ratio": f"{len(present)}/{len(CORE_HEADERS)}",
        "status": "attribution_recorded",
    }


class SLEEEngine:
    """Selective feature-attribution logger with latency and reasoning-drift tracking."""

    def __init__(self, drift_threshold: float = 0.35):
        self.drift_threshold = drift_threshold
        self.reference_importance: np.ndarray | None = None
        self.latencies_ms: list[float] = []
        self.explanations: list[dict] = []

    def explain_high_impact_action(
        self,
        action_id: str,
        x_sample: np.ndarray,
        baseline: np.ndarray,
        model_version: str = "v1",
    ) -> dict:
        """Compute lightweight additive feature attributions before a high-impact action."""
        t0 = time.perf_counter()
        raw_attr = np.abs(x_sample - baseline)
        total = float(np.sum(raw_attr))
        norm_attr = raw_attr / total if total > 1e-12 else np.zeros_like(raw_attr)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.latencies_ms.append(elapsed_ms)

        reasoning_drift = False
        if self.reference_importance is None:
            self.reference_importance = norm_attr.copy()
        else:
            l1_shift = float(np.sum(np.abs(norm_attr - self.reference_importance)))
            reasoning_drift = l1_shift > self.drift_threshold

        top_indices = np.argsort(norm_attr)[::-1][:5].tolist()
        record = {
            "action_id": action_id,
            "model_version": model_version,
            "top_features": top_indices,
            "latency_ms": round(elapsed_ms, 4),
            "reasoning_drift": reasoning_drift,
            "alert": "REASONING-DRIFT" if reasoning_drift else None,
        }
        self.explanations.append(record)
        return record

    def explain_with_shap_or_lime(
        self,
        action_id: str,
        x_sample: np.ndarray,
        background: np.ndarray,
        predict_fn,
        method: str = "shap",
    ) -> dict:
        """Compute real SHAP (KernelExplainer) or LIME (LimeTabularExplainer) attributions."""
        t0 = time.perf_counter()
        if method == "lime":
            from lime.lime_tabular import LimeTabularExplainer

            explainer = LimeTabularExplainer(background, mode="classification", verbose=False)
            exp = explainer.explain_instance(x_sample, predict_fn, num_features=5, num_samples=100)
            attr = np.zeros(len(x_sample), dtype=float)
            for feat_idx, weight in exp.as_map()[1]:
                attr[feat_idx] = abs(weight)
        else:
            import shap

            explainer = shap.KernelExplainer(predict_fn, background[:20])
            vals = explainer.shap_values(x_sample.reshape(1, -1), nsamples=50, silent=True)
            arr = vals[1] if isinstance(vals, list) else vals
            attr = np.abs(np.asarray(arr).reshape(-1))

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        self.latencies_ms.append(elapsed_ms)
        total = float(np.sum(attr))
        norm_attr = attr / total if total > 1e-12 else np.zeros_like(attr)

        reasoning_drift = False
        if self.reference_importance is None:
            self.reference_importance = norm_attr.copy()
        else:
            reasoning_drift = float(np.sum(np.abs(norm_attr - self.reference_importance))) > self.drift_threshold

        record = {
            "action_id": action_id,
            "method": method,
            "top_features": np.argsort(norm_attr)[::-1][:5].tolist(),
            "latency_ms": round(elapsed_ms, 4),
            "reasoning_drift": reasoning_drift,
            "alert": "REASONING-DRIFT" if reasoning_drift else None,
        }
        self.explanations.append(record)
        return record

    def latency_summary(self) -> dict:
        """Return median and p95 explanation latency in milliseconds."""
        if not self.latencies_ms:
            return {"median_ms": 0.0, "p95_ms": 0.0, "count": 0}
        arr = np.asarray(self.latencies_ms, dtype=float)
        return {
            "median_ms": round(float(np.median(arr)), 4),
            "p95_ms": round(float(np.percentile(arr, 95)), 4),
            "count": len(self.latencies_ms),
        }
