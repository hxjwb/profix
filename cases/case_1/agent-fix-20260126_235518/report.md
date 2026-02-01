# Case 1 stall diagnosis and fix report (iteration)

Date: 2026-01-26
Agent: gpt-5.2-codex

## Change in this iteration

Added a ratio trigger so the per-frame spike clamp only applies to very large
frames (frame_size/ideal > 2.0). This aims to reduce bitrate inflation when
frames are only mildly oversized.

Code change:
- `video/encoder_overshoot_detector.cc`
  - `kFrameUtilizationTrigger = 2.0`
  - clamp now only applied when ratio exceeds trigger.

## Test results

Output directory:
- `profix/cases/case_1/agent-fix-20260126_235518/simple_compare_20260126_235256/`

Summary (3 runs each):
- Baseline:
  - latency_p95_ms_mean=318.03
  - latency_p99_ms_mean=400.93
  - latency_mean_ms_mean=109.01
  - stall_rate_mean=0.01838
  - bitrate_kbps_mean_mean=16373.68
- Current:
  - latency_p95_ms_mean=350.42
  - latency_p99_ms_mean=421.12
  - latency_mean_ms_mean=110.57
  - stall_rate_mean=0.01960
  - bitrate_kbps_mean_mean=16856.11

Result: tail latency and stall rate regressed; bitrate increased. This change
is worse than baseline.

## Next steps

1. Revert the ratio-trigger and keep the always-on clamp with a lower cap (e.g., 2.5).
2. Consider shortening overshoot window for quicker adaptation without extra bitrate.

