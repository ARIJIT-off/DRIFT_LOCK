# DRIFTLOCK Website Investigation Report

**Tested URL:** https://www.nomadproject.io
**Timestamp (UTC):** 2026-12-06T00:49:01.667584+00:00
**Reachable:** True (HTTP 200, HTTPS/TLS)
**Response Latency:** 710.58 ms
**IBSM Snapshot SHA-256:** `5f9f7a233c30801ee1f07596b0c24dfcb07803690c5d2d4312b7630f84a662a3`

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

### Graph 1: `1_five_layer_scores_20261206_005202.png`
![1_five_layer_scores_20261206_005202.png](1_five_layer_scores_20261206_005202.png)

**What this means for `https://www.nomadproject.io`:** Shows how `https://www.nomadproject.io` scored across the 5 DRIFTLOCK layers: IBSM (`5.0/5`), PIASL (`5.0/5`), QQFSV (`5.0/5`), SLEE (`2.0/5` based on 2/5 core security headers), and CARS (`5.0/5`).

### Graph 2: `2_security_headers_20261206_005202.png`
![2_security_headers_20261206_005202.png](2_security_headers_20261206_005202.png)

**What this means for `https://www.nomadproject.io`:** For `https://www.nomadproject.io`, **2** of 5 core HTTP security headers are present (strict-transport-security, x-frame-options) and **3** are missing (content-security-policy, x-content-type-options, referrer-policy). **Why this graph matters:** HTTP security headers are the browser's first line of defense against clickjacking, MIME-sniffing, downgrade attacks, and XSS—showing exactly which protections are active or missing.

### Graph 3: `3_latency_overhead_20261206_005202.png`
![3_latency_overhead_20261206_005202.png](3_latency_overhead_20261206_005202.png)

**What this means for `https://www.nomadproject.io`:** `https://www.nomadproject.io` responded in **710.58 ms** (HTTP 200, HTTPS/TLS), which is **within normal plausibility bounds** compared to QQFSV's 15,000 ms temporal plausibility limit. **Why this graph matters:** Abnormal response latency or timeouts can indicate DoS conditions, upstream degradation, or tampering in automated telemetry pipelines.

## Scope Note
Passive HTTP/header inspection paired with DRIFTLOCK 5-layer checks; manuscript simulation metrics are synthetic model outputs, not live guarantees.
