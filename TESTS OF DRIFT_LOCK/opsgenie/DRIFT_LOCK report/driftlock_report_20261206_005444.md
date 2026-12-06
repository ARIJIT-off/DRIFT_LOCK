# DRIFTLOCK Website Investigation Report

**Tested URL:** https://www.atlassian.com/software/opsgenie
**Timestamp (UTC):** 2026-12-06T00:49:09.851591+00:00
**Reachable:** True (HTTP 200, HTTPS/TLS)
**Response Latency:** 895.72 ms
**IBSM Snapshot SHA-256:** `f2cf751470f295e77705c5a1242f31bdfc1bd83c21e3f3139f2fc8371953024c`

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

### Graph 1: `1_five_layer_scores_20261206_005444.png`
![1_five_layer_scores_20261206_005444.png](1_five_layer_scores_20261206_005444.png)

**What this means for `https://www.atlassian.com/software/opsgenie`:** Shows how `https://www.atlassian.com/software/opsgenie` scored across the 5 DRIFTLOCK layers: IBSM (`5.0/5`), PIASL (`5.0/5`), QQFSV (`5.0/5`), SLEE (`4.0/5` based on 4/5 core security headers), and CARS (`5.0/5`).

### Graph 2: `2_security_headers_20261206_005444.png`
![2_security_headers_20261206_005444.png](2_security_headers_20261206_005444.png)

**What this means for `https://www.atlassian.com/software/opsgenie`:** For `https://www.atlassian.com/software/opsgenie`, **4** of 5 core HTTP security headers are present (strict-transport-security, content-security-policy, x-frame-options, x-content-type-options) and **1** are missing (referrer-policy). **Why this graph matters:** HTTP security headers are the browser's first line of defense against clickjacking, MIME-sniffing, downgrade attacks, and XSS—showing exactly which protections are active or missing.

### Graph 3: `3_latency_overhead_20261206_005444.png`
![3_latency_overhead_20261206_005444.png](3_latency_overhead_20261206_005444.png)

**What this means for `https://www.atlassian.com/software/opsgenie`:** `https://www.atlassian.com/software/opsgenie` responded in **895.72 ms** (HTTP 200, HTTPS/TLS), which is **within normal plausibility bounds** compared to QQFSV's 15,000 ms temporal plausibility limit. **Why this graph matters:** Abnormal response latency or timeouts can indicate DoS conditions, upstream degradation, or tampering in automated telemetry pipelines.

## Scope Note
Passive HTTP/header inspection paired with DRIFTLOCK 5-layer checks; manuscript simulation metrics are synthetic model outputs, not live guarantees.
