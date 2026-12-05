import hashlib
import json

def create_snapshot(payload: dict) -> dict:
    serialized = json.dumps(payload, sort_keys=True).encode("utf-8")
    digest = hashlib.sha256(serialized).hexdigest()
    return {
        "sha256": digest,
        "windows_supported": ["48h", "30d", "90d"],
        "status": "snapshot_hashed_ready",
    }
