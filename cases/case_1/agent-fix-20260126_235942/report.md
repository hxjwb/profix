# Case 1 stall diagnosis and fix report (iteration)

Date: 2026-01-26
Agent: gpt-5.2-codex

## Change in this iteration

Changed direction to reduce bitrate inflation and increase responsiveness:
- Lowered per-frame clamp cap to 2.5 (always-on).
- Shortened overshoot window from 3000 ms to 1500 ms.

Code changes:
- `video/encoder_overshoot_detector.cc`
  - `kMaxFrameUtilizationFactor = 2.5`
  - removed ratio trigger; clamp always applies.
- `video/encoder_bitrate_adjuster.h`
  - `kWindowSizeMs = 1500`

## Test results

Output directory:
- `profix/cases/case_1/agent-fix-20260126_235942/simple_compare_20260126_235722/`

Summary (3 runs each):
- Baseline:
  - latency_p95_ms_mean=333.87
  - latency_p99_ms_mean=417.20
  - latency_mean_ms_mean=112.57
  - stall_rate_mean=0.01898
  - bitrate_kbps_mean_mean=16876.15
- Current:
  - latency_p95_ms_mean=354.60
  - latency_p99_ms_mean=425.36
  - latency_mean_ms_mean=120.83
  - stall_rate_mean=0.01908
  - bitrate_kbps_mean_mean=17260.99

Result: latency worsened and bitrate increased; this direction is not good.

## Next steps

1. Revert window change (back to 3000 ms) and keep clamp at 2.5 only.
2. Alternatively, apply clamp only to network utilization (not media) to reduce
   bitrate inflation.

