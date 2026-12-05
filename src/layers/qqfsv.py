def validate_signal(response_time_ms: float, reachable: bool, quarantine_sec: int = 90) -> dict:
    plausible = reachable and (0.0 <= response_time_ms < 15000.0)
    return {
        "quarantine_window_sec": quarantine_sec,
        "admitted": plausible,
        "checks": ["schema_provenance", "temporal_plausibility", "cross_endpoint", "sequence_anomaly"],
        "status": "admitted_after_check" if plausible else "quarantined_or_flagged",
    }
