# DRIFTLOCK Website Investigation Report

**Tested URL:** https://osf.io
**Timestamp (UTC):** 2026-12-06T00:49:01.402150+00:00
**Reachable:** True (HTTP 200, HTTPS/TLS)
**Response Latency:** 1108.06 ms
**IBSM Snapshot SHA-256:** `66120ac2db86062e8efa73d4b33e7ccc47f9a937a3927fe6bbfac22f16224be8`

## 5-Layer DRIFTLOCK Overlay Summary
- **IBSM:** snapshot_hashed_ready
- **PIASL:** authenticated_envelope_ok
- **QQFSV:** admitted_after_check
- **SLEE:** attribution_recorded
- **CARS:** checkpoint_armed

### How to Read the 0–5 Layer Scores
- **(0/5):** Check failed or could not be verified (e.g., 0/5 security headers present, or missing cryptographic/snapshot proof).
- **(1/5):** Minimal pass (e.g., 1/5 security headers present, or QQFSV flagged/quarantined the target due to timeout/unreachability).
- **(2/5):** Weak posture (2/5 core security headers present; 3 missing).
- **(3/5):** Moderate posture (3/5 core security headers present; 2 missing).
- **(4/5):** Strong posture (4/5 core security headers present; 1 missing).
- **(5/5):** Full pass (all 5/5 core security headers present, or full cryptographic/snapshot/quarantine/checkpoint verification).

## Visual Analysis (URL-Specific Graphs)

### Graph 1: `1_five_layer_scores_20261206_005158.png`
![1_five_layer_scores_20261206_005158.png](1_five_layer_scores_20261206_005158.png)

**What this means for `https://osf.io`:** Shows how `https://osf.io` scored across the 5 DRIFTLOCK layers: IBSM (`5.0/5`), PIASL (`5.0/5`), QQFSV (`5.0/5`), SLEE (`4.0/5` based on 4/5 core security headers), and CARS (`5.0/5`).

### Graph 2: `2_security_headers_20261206_005158.png`
![2_security_headers_20261206_005158.png](2_security_headers_20261206_005158.png)

**What this means for `https://osf.io`:** For `https://osf.io`, **4** of 5 core HTTP security headers are present (strict-transport-security, x-frame-options, x-content-type-options, referrer-policy) and **1** are missing (content-security-policy). **Why this graph matters:** HTTP security headers are the browser's first line of defense against clickjacking, MIME-sniffing, downgrade attacks, and XSS—showing exactly which protections are active or missing.

### Graph 3: `3_latency_overhead_20261206_005158.png`
![3_latency_overhead_20261206_005158.png](3_latency_overhead_20261206_005158.png)

**What this means for `https://osf.io`:** `https://osf.io` responded in **1108.06 ms** (HTTP 200, HTTPS/TLS), which is **within normal plausibility bounds** compared to QQFSV's 15,000 ms temporal plausibility limit. **Why this graph matters:** Abnormal response latency or timeouts can indicate DoS conditions, upstream degradation, or tampering in automated telemetry pipelines.

## Scope Note
Passive HTTP/header inspection paired with DRIFTLOCK 5-layer checks; manuscript simulation metrics are synthetic model outputs, not live guarantees.
