# Case 1 stall diagnosis and fix report (iteration)

Date: 2026-01-26
Agent: gpt-5.2-codex

## Change in this iteration

Reduced the per-frame spike utilization clamp from 4.0 to 3.0 to limit bitrate
inflation while keeping latency improvements.

Code change:
- `video/encoder_overshoot_detector.cc`
  - `kMaxFrameUtilizationFactor = 3.0` (was 4.0)

## Test results

Output directory:
- `profix/cases/case_1/agent-fix-20260126_234918/simple_compare_20260126_234702/`

Summary (3 runs each):
- Baseline:
  - latency_p95_ms_mean=318.48
  - latency_p99_ms_mean=405.39
  - latency_mean_ms_mean=109.78
  - stall_rate_mean=0.01829
  - bitrate_kbps_mean_mean=16726.22
- Current:
  - latency_p95_ms_mean=317.77
  - latency_p99_ms_mean=411.95
  - latency_mean_ms_mean=104.93
  - stall_rate_mean=0.01847
  - bitrate_kbps_mean_mean=17107.43

Result: mean latency improved; p95 similar; p99 slightly worse; stall rate
roughly flat; bitrate still higher than baseline but within a smaller delta.

## Next steps

1. Introduce a ratio threshold before clamp (e.g., only apply when
   frame_size/ideal > 2.0) to reduce bitrate inflation on mild spikes.
2. Re-test and compare bitrate and p99 behavior.

