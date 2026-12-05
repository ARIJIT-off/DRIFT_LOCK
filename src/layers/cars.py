def checkpoint_state(snapshot_hash: str, interval_hours: int = 6) -> dict:
    return {
        "checkpoint_interval_h": interval_hours,
        "anchor_hash": snapshot_hash,
        "rollback_policy": "pre_drift_verified_snapshot_required",
        "status": "checkpoint_armed",
    }
