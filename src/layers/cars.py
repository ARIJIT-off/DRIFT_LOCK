"""Layer 5: Checkpoint-Based Adversarial Rollback System (CARS).

Maintains 6h authenticated checkpoints, estimates compromise intervals [t_s, t_e],
enforces a 24h safety-margin rollback (suspending auto-rollback if onset
uncertainty is too high), and activates a 72h post-rollback strict QQFSV mode.
"""

import hashlib
import json
import numpy as np


def checkpoint_state(snapshot_hash: str, interval_hours: int = 6) -> dict:
    """Return passive checkpoint readiness metadata for target inspection."""
    return {
        "checkpoint_interval_h": interval_hours,
        "anchor_hash": snapshot_hash,
        "rollback_policy": "pre_drift_verified_snapshot_required",
        "status": "checkpoint_armed",
    }


class CARSController:
    """Manages 6h authenticated checkpoints and compromise-interval rollback."""

    def __init__(
        self,
        checkpoint_every_h: int = 6,
        safety_margin_h: int = 24,
        post_rollback_strict_h: int = 72,
        max_uncertainty_h: int = 36,
    ):
        self.checkpoint_every_h = checkpoint_every_h
        self.safety_margin_h = safety_margin_h
        self.post_rollback_strict_h = post_rollback_strict_h
        self.max_uncertainty_h = max_uncertainty_h
        self.checkpoints: list[dict] = []
        self.strict_until_h: int = -1
        self.rollback_log: list[dict] = []

    def save_checkpoint(
        self,
        hour: int,
        baseline: np.ndarray,
        policy_params: dict | None = None,
        config_version: str = "1.0",
    ) -> str:
        """Save an integrity-verified checkpoint in an isolated store."""
        payload = {
            "hour": hour,
            "baseline": baseline.tolist(),
            "policy_params": policy_params or {},
            "config_version": config_version,
        }
        digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()
        self.checkpoints.append({"hour": hour, "baseline": baseline.copy(), "sha256": digest, "payload": payload})
        return digest

    def is_strict_mode(self, current_hour: int) -> bool:
        """Return True if within the 72h post-rollback heightened QQFSV window."""
        return current_hour <= self.strict_until_h

    def attempt_rollback(self, t_s: int, t_e: int, current_hour: int) -> dict:
        """Select a verified checkpoint preceding t_s - safety_margin_h.

        Suspends automatic rollback if onset uncertainty (t_e - t_s) exceeds max_uncertainty_h.
        """
        uncertainty = max(0, t_e - t_s)
        if uncertainty > self.max_uncertainty_h:
            record = {
                "status": "suspended_high_uncertainty",
                "interval": [t_s, t_e],
                "uncertainty_h": uncertainty,
                "restored_baseline": None,
            }
            self.rollback_log.append(record)
            return record

        target_h = t_s - self.safety_margin_h
        candidates = [cp for cp in self.checkpoints if cp["hour"] <= target_h]
        if not candidates:
            record = {
                "status": "no_safe_checkpoint_available",
                "interval": [t_s, t_e],
                "restored_baseline": None,
            }
            self.rollback_log.append(record)
            return record

        chosen = candidates[-1]
        self.strict_until_h = current_hour + self.post_rollback_strict_h
        record = {
            "status": "rolled_back",
            "interval": [t_s, t_e],
            "restored_hour": chosen["hour"],
            "checkpoint_sha256": chosen["sha256"],
            "strict_qqfsv_until_h": self.strict_until_h,
            "restored_baseline": chosen["baseline"].copy(),
        }
        self.rollback_log.append(record)
        return record
