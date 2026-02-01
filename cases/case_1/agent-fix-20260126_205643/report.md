# Case 1 Stall Fix Report

## Summary
Stalls are dominated by send-side gaps during large frame bursts. The
frame-dropper in `VideoStreamEncoder` was hard-disabled, so large frames
accumulated in the pacer queue and created long send gaps. I restored the
original frame-dropper enable condition to allow drops when the rate controller
is not trusted and frame dropping is not force-disabled.

## Evidence (stall_windows)
Send-side gap dominates while recv/dec gaps are low and there is no loss/rtx:

`profix/cases/case_1/session_0/stall_window_1.txt`
```
[WINDOW_SUMMARY]
max_frame_e2e_ms=521 loss_packets=0 nack_sent=0 rtx_recv=0 fec_recv=0
p50_one_way_ms=125 p95_one_way_ms=126
p95_send_gap_ms=324 p95_net_gap_ms=240 p95_recv_gap_ms=32 p95_dec_gap_ms=31
coarse_tags=SEND_GAP_DOMINANT
```

Large delta frame with long send span aligns with stall gap:
```
20) rtp_ts=800463323 frame_type=delta frame_size_bytes=263499 ... first_send_ms=1815911127 last_send_ms=1815911242 ...
```

Another sample shows the same pattern:

`profix/cases/case_1/session_2/stall_window_2.txt`
```
[WINDOW_SUMMARY]
max_frame_e2e_ms=629 loss_packets=0 nack_sent=0 rtx_recv=0 fec_recv=0
p50_one_way_ms=116 p95_one_way_ms=161
p95_send_gap_ms=411 p95_net_gap_ms=202 p95_recv_gap_ms=1 p95_dec_gap_ms=26
coarse_tags=SEND_GAP_DOMINANT
```
```
9) rtp_ts=990780801 frame_type=delta frame_size_bytes=263930 ... first_send_ms=1815959615 last_send_ms=1815959725 ...
```

## Root Cause
`VideoStreamEncoder` had frame dropping hard-disabled, preventing the leaky
bucket dropper from shedding large bursts. This lets large frames occupy the
pacer queue, creating long send gaps even without packet loss.

## Fix
Restore the original logic to enable frame dropping when:
- frame dropping is not force-disabled, and
- encoder rate controller is not trusted.

File: `video/video_stream_encoder.cc`

## Potential Side Effects
- Slightly higher frame drop rate during congestion or large-frame bursts.
- Potential small increase in visual temporal smoothness variability, but lower
  stalls and better tail latency.

## Validation (A/B simple compare, 3 runs each)
Output folder copied here:
`profix/cases/case_1/agent-fix-20260126_205643/simple_compare_case1_fix_20260126_204545`

Key metrics (mean):
- latency_mean_ms: 112.54 -> 96.34 (-14.4%)
- latency_p95_ms: 333.07 -> 277.13 (-16.8%)
- latency_p99_ms: 422.02 -> 393.92 (-6.7%)
- stall_count: 2.00 -> 1.67 (-16.7%)
- stall_duration_ms: 238.67 -> 190.00 (-20.4%)
- stall_rate: 0.01920 -> 0.01527 (-20.5%)
- latency_p50_ms: 32.00 -> 37.33 (+5.33ms)

## Tools Used
- Manual parsing of stall_windows text files
- `profix/run_simple_compare.sh` (manual workflow)
- `profix/analyze_prfl_frames.py`

