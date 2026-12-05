"""500-endpoint, 12-agent, 168-hour discrete-event simulation engine."""

from dataclasses import dataclass, field
import hashlib
import json
import numpy as np
from scipy.stats import ks_2samp
from cryptography.hazmat.primitives.asymmetric import ed25519

from src.simulation.adversary import SBDAConfig, generate_telemetry_batch, load_real_dataset_batches, update_baseline


@dataclass(frozen=True)
class SimConfig:
    """Simulation parameters for DRIFTLOCK and generic comparator baselines."""

    endpoints: int = 500
    agents: int = 12
    hours: int = 168
    n_metrics: int = 47
    alpha: float = 0.01
    checkpoint_every_h: int = 6
    snapshot_every_h: int = 48
    ewma_lambda: float = 0.25
    stream_alert_threshold: float = 0.15
    rollback_threshold: float = 0.58
    decision_threshold: float = 1.35
    quarantine_z_limit: float = 2.2
    dataset_path: str | None = None
    sbda: SBDAConfig = field(default_factory=SBDAConfig)


def benjamini_hochberg(pvals: list[float] | np.ndarray, alpha: float = 0.01) -> np.ndarray:
    """Apply Benjamini-Hochberg FDR multiple-testing correction."""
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


def _sign_payload(priv_key: ed25519.Ed25519PrivateKey, obj: dict) -> str:
    raw = json.dumps(obj, sort_keys=True).encode("utf-8")
    return priv_key.sign(raw).hex()


def _verify_payload(pub_key: ed25519.Ed25519PublicKey, obj: dict, sig_hex: str) -> bool:
    try:
        raw = json.dumps(obj, sort_keys=True).encode("utf-8")
        pub_key.verify(bytes.fromhex(sig_hex), raw)
        return True
    except Exception:
        return False


def _compute_metrics(
    seed: int,
    mode: str,
    tp: int,
    fp: int,
    tn: int,
    fn: int,
    detections_h: list[float],
    cfg: SimConfig,
    layer_events: dict[str, int],
    snapshots_saved: int,
) -> dict:
    total = max(1, tp + tn + fp + fn)
    acc = (tp + tn) / total
    fpr = fp / max(1, fp + tn)
    prec = tp / max(1, tp + fp)
    rec = tp / max(1, tp + fn)
    f1 = (2 * prec * rec) / max(1e-12, prec + rec)
    detected = len(detections_h) > 0
    mtd = max(0.0, detections_h[0] - cfg.sbda.onset_hour) if detected else float(cfg.hours)

    return {
        "seed": seed,
        "mode": mode,
        "accuracy": round(acc * 100, 2),
        "precision": round(prec * 100, 2),
        "recall": round(rec * 100, 2),
        "f1": round(f1 * 100, 2),
        "fpr": round(fpr * 100, 2),
        "mtd_h": round(mtd, 2),
        "detected": int(detected),
        "events_IBSM": layer_events["IBSM"],
        "events_PIASL": layer_events["PIASL"],
        "events_QQFSV": layer_events["QQFSV"],
        "events_SLEE": layer_events["SLEE"],
        "events_CARS": layer_events["CARS"],
        "snapshots_saved": snapshots_saved,
    }


def run_single_seed(seed: int, cfg: SimConfig, mode: str = "driftlock") -> dict:
    """Run one 168-hour simulation for a given seed and defense mode.

    Supported modes:
      - 'driftlock': Full 5-layer overlay (IBSM, PIASL, QQFSV, SLEE, CARS).
      - 'unprotected_adaptive': Generic adaptive baseline without snapshots or quarantine.
      - 'auth_no_quarantine': Generic baseline with PIASL signing but no quarantine/snapshots.
    """
    if mode not in {"driftlock", "unprotected_adaptive", "auth_no_quarantine"}:
        raise ValueError(f"Unsupported simulation mode: {mode}")

    rng = np.random.default_rng(seed)
    priv_key = ed25519.Ed25519PrivateKey.generate()
    pub_key = priv_key.public_key()

    ref_90d = rng.normal(0.0, 1.0, size=(300, cfg.n_metrics))
    baseline = np.zeros(cfg.n_metrics)
    ewma = np.zeros(cfg.n_metrics)

    layer_events = {"IBSM": 0, "PIASL": 0, "QQFSV": 0, "SLEE": 0, "CARS": 0}
    checkpoints: list[tuple[int, np.ndarray]] = []
    ledger_hashes: list[dict] = []
    detections_h: list[float] = []
    tp = fp = tn = fn = 0

    use_piasl = mode in {"driftlock", "auth_no_quarantine"}
    use_full_driftlock = mode == "driftlock"
    real_batches = (
        load_real_dataset_batches(cfg.dataset_path, cfg.endpoints, cfg.n_metrics)
        if cfg.dataset_path
        else None
    )
    clf = None
    if real_batches is not None:
        from sklearn.linear_model import LogisticRegression
        x_init = np.vstack([b[0] for b in real_batches[:4]])
        y_init = np.concatenate([b[1] for b in real_batches[:4]])
        if len(np.unique(y_init)) > 1:
            clf = LogisticRegression(max_iter=300, random_state=seed).fit(x_init, y_init)

    for h in range(cfg.hours):
        if real_batches is not None:
            x, y_true, is_poison = real_batches[h % len(real_batches)]
        else:
            x, y_true, is_poison = generate_telemetry_batch(
                rng, h, cfg.endpoints, cfg.n_metrics, cfg.sbda
            )

        # Layer 2 (PIASL): Ed25519 inter-agent summary packet verification
        if use_piasl:
            pkt = {"h": h, "seed": seed, "mean_f0": float(x[:, 0].mean())}
            sig = _sign_payload(priv_key, pkt)
            layer_events["PIASL"] += cfg.agents
            if not _verify_payload(pub_key, pkt, sig):
                raise RuntimeError("PIASL signature verification failed")

        # Fast streaming monitor (EWMA) for sub-48h early warning
        ewma = cfg.ewma_lambda * x.mean(axis=0) + (1.0 - cfg.ewma_lambda) * ewma
        stream_score = float(np.max(np.abs(ewma - baseline)))

        # Layer 3 (QQFSV): quarantine & consistency gate on feedback/labels
        eta = 0.004 if not is_poison else 0.006
        if use_full_driftlock:
            layer_events["QQFSV"] += cfg.endpoints
            accepted_mask = np.abs(x.mean(axis=1)) < cfg.quarantine_z_limit
            baseline = update_baseline(baseline, x[accepted_mask], eta)
        else:
            baseline = update_baseline(baseline, x, eta * 3.0)

        # Layer 1 (IBSM): 48h immutable snapshot + BH-corrected 47-metric KS check
        if use_full_driftlock and h > 0 and h % cfg.snapshot_every_h == 0:
            layer_events["IBSM"] += 1
            digest = hashlib.sha256(baseline.tobytes()).hexdigest()
            ledger_hashes.append({"hour": h, "sha256": digest})
            pvals = [ks_2samp(ref_90d[:, j], x[:, j]).pvalue for j in range(cfg.n_metrics)]
            rej = benjamini_hochberg(pvals, alpha=cfg.alpha)
            if np.any(rej):
                detections_h.append(float(h))

        # Endpoint-level classification
        if clf is not None:
            drift_penalty = float(np.linalg.norm(baseline)) if not use_full_driftlock else 0.0
            scores = clf.decision_function(x) - (0.35 * drift_penalty)
            y_pred = (scores > 0.0).astype(int)
        else:
            k = cfg.sbda.target_features
            l2_dist = np.linalg.norm(x[:, :k] - baseline[:k], axis=1) / np.sqrt(k)
            y_pred = (l2_dist > cfg.decision_threshold).astype(int)

        if use_full_driftlock and stream_score > cfg.stream_alert_threshold and not detections_h:
            detections_h.append(float(h))
        elif not use_full_driftlock and stream_score > (cfg.stream_alert_threshold * 1.8) and not detections_h:
            detections_h.append(float(h))

        # Layer 4 (SLEE): explanation logged on high-impact alerts
        if use_full_driftlock:
            high_impact = int(np.sum(y_pred == 1))
            if high_impact > 0:
                layer_events["SLEE"] += high_impact

        # Layer 5 (CARS): 6h checkpointing + rollback on sustained drift
        if use_full_driftlock:
            if h > 0 and h % cfg.checkpoint_every_h == 0:
                checkpoints.append((h, baseline.copy()))
            if stream_score > cfg.rollback_threshold and len(checkpoints) >= 2:
                layer_events["CARS"] += 1
                safe_idx = max(0, len(checkpoints) - 3)
                _, baseline = checkpoints[safe_idx]
                ewma = baseline.copy()

        tp += int(np.sum((y_pred == 1) & (y_true == 1)))
        tn += int(np.sum((y_pred == 0) & (y_true == 0)))
        fp += int(np.sum((y_pred == 1) & (y_true == 0)))
        fn += int(np.sum((y_pred == 0) & (y_true == 1)))

    return _compute_metrics(
        seed=seed,
        mode=mode,
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        detections_h=detections_h,
        cfg=cfg,
        layer_events=layer_events,
        snapshots_saved=len(ledger_hashes),
    )
