# Case 1 stall diagnosis and fix report (iteration)

Date: 2026-01-26
Agent: gpt-5.2-codex

## Change in this iteration

Added a per-frame spike clamp to overshoot detection so a single oversized
frame can immediately raise utilization factor (bounded), improving reaction
speed to large frame spikes.

Code change:
- `video/encoder_overshoot_detector.cc`
  - `kMaxFrameUtilizationFactor = 4.0`
  - utilization factor now uses `max(previous, frame_size/ideal)` with cap.

## Test results

Output directory:
- `profix/cases/case_1/agent-fix-20260126_234248/simple_compare_20260126_234026/`

Summary (3 runs each):
- Baseline:
  - latency_p95_ms_mean=351.48
  - latency_p99_ms_mean=424.93
  - latency_mean_ms_mean=117.90
  - stall_rate_mean=0.01916
  - bitrate_kbps_mean_mean=16712.08
- Current:
  - latency_p95_ms_mean=336.95
  - latency_p99_ms_mean=415.43
  - latency_mean_ms_mean=111.85
  - stall_rate_mean=0.01862
  - bitrate_kbps_mean_mean=16991.41

Result: tail latency and mean latency improved vs baseline, stall rate slightly
lower. Bitrate increased modestly.

## Next steps

1. If we want to limit bitrate inflation, reduce `kMaxFrameUtilizationFactor`
   (e.g., 3.0) and retest.
2. Validate on more sessions to ensure no regressions on stability.

