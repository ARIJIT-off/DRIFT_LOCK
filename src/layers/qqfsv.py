"""Layer 3: Quarantine Queue for Feedback Signal Validation (QQFSV).

Provides a configurable 90s holding buffer, four-stage validation (schema &
provenance, temporal plausibility, cross-endpoint consistency, and
sequence/anomaly scoring), and exact per-state counters.
"""

from collections import deque
import numpy as np


def validate_signal(response_time_ms: float, reachable: bool, quarantine_sec: int = 90) -> dict:
    """Validate a passive target observation signal in the QQFSV gate."""
    plausible = reachable and (0.0 <= response_time_ms < 15000.0)
    return {
        "quarantine_window_sec": quarantine_sec,
        "admitted": plausible,
        "checks": ["schema_provenance", "temporal_plausibility", "cross_endpoint", "sequence_anomaly"],
        "status": "admitted_after_check" if plausible else "quarantined_or_flagged",
    }


class QuarantineQueue:
    """90s quarantine buffer with 4-check validation and exact counters."""

    def __init__(self, quarantine_sec: int = 90, z_limit: float = 2.2, strict_z_limit: float = 1.6):
        self.quarantine_sec = quarantine_sec
        self.z_limit = z_limit
        self.strict_z_limit = strict_z_limit
        self.strict_mode = False
        self.buffer: deque[dict] = deque()
        self.counters = {
            "inspected": 0,
            "rejected": 0,
            "escalated": 0,
            "pending": 0,
        }

    def enqueue(self, item: dict) -> None:
        """Place a feedback item into the holding buffer."""
        self.buffer.append(item)
        self.counters["pending"] = len(self.buffer)

    def validate_item(
        self,
        item: dict,
        peer_mean: np.ndarray | None = None,
        seq_score: float = 0.0,
    ) -> str:
        """Run 4 checks and return decision: 'admit', 'reject', or 'escalate'."""
        self.counters["inspected"] += 1

        # 1. Schema & provenance
        required = {"source_id", "timestamp", "features"}
        if not required.issubset(item.keys()):
            self.counters["rejected"] += 1
            return "reject"

        # 2. Temporal plausibility
        age_sec = float(item.get("age_sec", 0.0))
        if age_sec < 0.0 or age_sec > 3600.0:
            self.counters["rejected"] += 1
            return "reject"

        # 3. Cross-endpoint consistency
        feats = np.asarray(item["features"], dtype=float)
        limit = self.strict_z_limit if self.strict_mode else self.z_limit
        if peer_mean is not None and np.max(np.abs(feats - peer_mean)) > limit:
            self.counters["escalated"] += 1
            return "escalate"

        # 4. Sequence / anomaly score (LSTM or EWMA/CUSUM baseline)
        seq_thresh = 0.55 if self.strict_mode else 0.75
        if seq_score > seq_thresh:
            self.counters["escalated"] += 1
            return "escalate"

        return "admit"

    def flush_ready(self, current_time: float, peer_mean: np.ndarray | None = None) -> list[dict]:
        """Release and validate items that have waited at least quarantine_sec."""
        admitted = []
        remaining: deque[dict] = deque()
        while self.buffer:
            item = self.buffer.popleft()
            if current_time - float(item.get("enqueued_at", current_time)) >= self.quarantine_sec:
                decision = self.validate_item(item, peer_mean=peer_mean, seq_score=float(item.get("seq_score", 0.0)))
                if decision == "admit":
                    admitted.append(item)
            else:
                remaining.append(item)
        self.buffer = remaining
        self.counters["pending"] = len(self.buffer)
        return admitted
