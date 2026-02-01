# WebRTC Stall Diagnosis and Fix Report

## Phase A — Scan and Structure
- Sampled `profix/cases/case_1/session_{0,1,2}/stall_window_*.txt`.
- All windows are H264, 1080p, ~28–29 fps, RTX enabled, no FEC.
- Stalls are tagged `SEND_GAP_DOMINANT` and show no packet loss or NACKs.

## Phase B — Clustering and Patterns
Across all 7 stall windows:
- `p95_send_gap_ms` is consistently high (324–395 ms), while
  `p95_recv_gap_ms` stays low (1–33 ms) and `loss_packets=0`.
- `p95_net_gap_ms` is elevated (199–250 ms) but not as dominant as send gaps.
- Large delta frames (150–260 KB) appear right before the stall gaps.

Interpretation: stalls are dominated by sender-side pacing/overshoot after
large frames, not by packet loss or decoder jitter.

## Phase C — Representative Stalls (Evidence Lines)

### Case A: `session_0/stall_window_1.txt`
Window summary shows dominant send gap and no loss:
```
L3:stall_rtp_ts=800463323 stall_gap_ms=126 frame_count_in_window=30
L5:max_frame_e2e_ms=521 loss_packets=0 nack_sent=0 rtx_recv=0 fec_recv=0
L7:p95_send_gap_ms=324 p95_net_gap_ms=240 p95_recv_gap_ms=32 p95_dec_gap_ms=31
```

Large frame followed by a 115 ms send gap (first_send_ms 1815911127 -> 1815911242):
```
L29:20) rtp_ts=800463323 frame_size_bytes=263499 ... first_send_ms=1815911127 last_send_ms=1815911242
L30:21) rtp_ts=800466473 frame_size_bytes=84951 ... first_send_ms=1815911242 last_send_ms=1815911278
```

### Case B: `session_2/stall_window_2.txt`
Window summary shows dominant send gap and no loss:
```
L3:stall_rtp_ts=1457126606 stall_gap_ms=120 frame_count_in_window=30
L5:max_frame_e2e_ms=587 loss_packets=0 nack_sent=0 rtx_recv=0 fec_recv=0
L7:p95_send_gap_ms=395 p95_net_gap_ms=199 p95_recv_gap_ms=1 p95_dec_gap_ms=23
```

Large frame followed by a 100 ms send gap (first_send_ms 1831900008 -> 1831900108):
```
L18:9) rtp_ts=1457092046 frame_size_bytes=232339 ... first_send_ms=1831900008 last_send_ms=1831900108
L19:10) rtp_ts=1457095196 frame_size_bytes=97119  ... first_send_ms=1831900108 last_send_ms=1831900150
```

## Phase D — Fix and Validation

### Code Changes
1) Re-enable frame dropping when allowed (not force-disabled and encoder rate
   controller is not trusted).
   - File: `video/video_stream_encoder.cc`
   - Rationale: allow controlled dropping to prevent long sender queues.

2) Use p90 of network utilization (instead of mean) in overshoot detector.
   - File: `video/encoder_overshoot_detector.cc`
   - Rationale: react faster to bursty large-frame spikes that create stalls.

### Potential Side Effects
- More aggressive bitrate reduction on bursty encoders may reduce short-term
  quality or slow ramp-up.
- Frame dropping could slightly reduce temporal smoothness during overload.

### Verification
Commands:
- `ninja -C out/t`
- `python3 profix/run_simple_compare_safe.py --out profix/cases/case_1/agent-fix-20260127_004618 --runs 2 --build`

Results (`summary.json`):
- Stall count mean: **2.33 -> 0**
- Stall duration mean: **273.7 ms -> 0 ms**
- Stall rate mean: **0.0220 -> 0.0000**
- Latency p95 mean: **300.1 ms -> 154.6 ms**
- Latency mean: **102.1 ms -> 58.5 ms**

Artifacts (analysis + plots) are in:
`profix/cases/case_1/agent-fix-20260127_004618/`
