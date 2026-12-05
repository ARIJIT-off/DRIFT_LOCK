import time
from datetime import datetime, timezone
from urllib.parse import urlparse
import httpx
from src.layers.ibsm import create_snapshot
from src.layers.piasl import sign_and_verify_envelope
from src.layers.qqfsv import validate_signal
from src.layers.slee import score_features
from src.layers.cars import checkpoint_state

def normalize_url(raw: str) -> str:
    url = raw.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    if not parsed.netloc:
        raise ValueError("Invalid website link")
    return url

def process_website(raw_url: str) -> dict:
    url = normalize_url(raw_url)
    start = time.perf_counter()
    status_code = None
    transport = "unknown"
    headers_dict = {}
    error_msg = None

    try:
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            resp = client.get(url)
            status_code = resp.status_code
            headers_dict = dict(resp.headers)
            transport = "HTTPS/TLS" if str(resp.url).startswith("https://") else "HTTP (Unencrypted)"
    except Exception as exc:
        error_msg = str(exc)

    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    reachable = error_msg is None

    ibsm = create_snapshot({
        "url": url,
        "status_code": status_code,
        "latency_ms": latency_ms,
        "headers_count": len(headers_dict),
    })
    piasl = sign_and_verify_envelope({
        "url": url,
        "status_code": status_code,
        "snapshot_sha256": ibsm["sha256"],
    })
    qqfsv = validate_signal(latency_ms, reachable)
    slee = score_features(headers_dict)
    cars = checkpoint_state(ibsm["sha256"])

    return {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "target_url": url,
        "reachable": reachable,
        "status_code": status_code,
        "transport": transport,
        "latency_ms": latency_ms,
        "error": error_msg,
        "layers": {
            "IBSM": ibsm,
            "PIASL": piasl,
            "QQFSV": qqfsv,
            "SLEE": slee,
            "CARS": cars,
        },
        "scope_note": (
            "Passive HTTP/header inspection paired with DRIFTLOCK 5-layer checks; "
            "manuscript simulation metrics are synthetic model outputs, not live guarantees."
        ),
    }
