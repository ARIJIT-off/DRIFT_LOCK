CORE_HEADERS = [
    "strict-transport-security",
    "content-security-policy",
    "x-frame-options",
    "x-content-type-options",
    "referrer-policy",
]

def score_features(headers: dict) -> dict:
    lower = {k.lower(): v for k, v in headers.items()}
    present = [h for h in CORE_HEADERS if h in lower]
    missing = [h for h in CORE_HEADERS if h not in lower]
    return {
        "present_headers": present,
        "missing_headers": missing,
        "score_ratio": f"{len(present)}/{len(CORE_HEADERS)}",
        "status": "attribution_recorded",
    }
