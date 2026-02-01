# Case 1 stall diagnosis and fix report (iteration)

Date: 2026-01-26
Agent: gpt-5.2-codex

## Change in this iteration

Made overshoot detection more sensitive to large-frame spikes by using
`max(mean, p90)` utilization instead of a pure mean. This is intended to
react faster when a few oversized frames push send gaps.

Code change:
- `video/encoder_overshoot_detector.cc`
  - New p90 percentile helper and percentile-based utilization factor.

## Test results

Output directory:
- `profix/cases/case_1/agent-fix-20260126_233911/simple_compare_20260126_233645/`

Summary (3 runs each):
- Baseline:
  - latency_p95_ms_mean=336.77
  - latency_p99_ms_mean=421.33
  - stall_rate_mean=0.01921
  - bitrate_kbps_mean_mean=17057.50
  - bitrate_kbps_p95_mean=19206.12
- Current:
  - latency_p95_ms_mean=360.67
  - latency_p99_ms_mean=432.76
  - stall_rate_mean=0.01934
  - bitrate_kbps_mean_mean=16955.14
  - bitrate_kbps_p95_mean=19088.81

Result: tail latency regressed vs baseline; stall rate roughly unchanged; mean
bitrate slightly lower. This change does not improve stalls.

## Next steps

1. Try a frame-size-triggered clamp before overshoot adjustment, only when
   encoded frame exceeds ideal size by a fixed ratio.
2. Consider a shorter overshoot window (e.g., 1s) to improve responsiveness.
3. Re-run compare and confirm improvement in tail latency.

