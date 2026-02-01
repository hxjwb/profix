# Case 1 stall diagnosis and fix report

Date: 2026-01-26
Agent: gpt-5.2-codex

## Phase A - Scan and structure

Sampled stall windows across sessions show a consistent profile:
- `coarse_tags=SEND_GAP_DOMINANT`
- No loss or recovery activity (`loss_packets=0`, `nack_sent=0`, `rtx_recv=0`)
- High send gap percentile relative to net/recv/dec gaps

Evidence:
- `session_0/stall_window_1.txt` shows `stall_gap_ms=126`, `p95_send_gap_ms=324`,
  `p95_net_gap_ms=240`, `p95_recv_gap_ms=32`, `p95_dec_gap_ms=31`.
- `session_2/stall_window_1.txt` shows `stall_gap_ms=115`, `p95_send_gap_ms=357`,
  `p95_net_gap_ms=162`, `p95_recv_gap_ms=27`, `p95_dec_gap_ms=22`.

## Phase B - Patterning

The dominant pattern is sender-side bursty frames causing long send spans,
while network and decode gaps remain moderate. Large delta frames often span
~110ms from first_send to last_send, aligning with observed stall gaps.

## Phase C - Representative stalls (with evidence)

### Case A: session_0/stall_window_1
Large delta frame send span:
- `rtp_ts=800463323` has `frame_size_bytes=263499`
- `first_send_ms=1815911127`, `last_send_ms=1815911242` (115ms span)
This aligns with `stall_gap_ms=126` and `p95_send_gap_ms=324`.

### Case B: session_2/stall_window_1
Large delta frame send span:
- `rtp_ts=1021476531` has `frame_size_bytes=233116`
- `first_send_ms=1817611160`, `last_send_ms=1817611273` (113ms span)
This aligns with `stall_gap_ms=115` and `p95_send_gap_ms=357`.

## Phase D - Fix and validation

### Change summary
Applied an adaptive burst interval in the pacer when the expected queue time
exceeds a threshold and video is queued. This allows short-term burst sending
to drain oversized video frames without waiting for strictly paced target time.

Code changes:
- `modules/pacing/pacing_controller.cc`
  - Add adaptive burst thresholds (80ms trigger, 120ms cap)
  - Compute `adaptive_burst_interval_` in `MaybeUpdateMediaRateDueToLongQueue()`
  - Use max of configured and adaptive burst intervals for send timing
- `modules/pacing/pacing_controller.h`
  - Add `adaptive_burst_interval_` member

Potential side effects:
- More bursty sends can increase queueing on shared links or increase loss
  if network capacity is overestimated.
- Audio/video interleaving could shift slightly due to more aggressive video
  draining during large-frame spikes.

### Build
`ninja -C out/t` (success)

### Compare test
Output directory (copied here):
- `profix/cases/case_1/agent-fix-20260126_231109/simple_compare_20260126_231132/`

Summary (3 runs each):
- Baseline: `latency_p95_ms_mean=451.9`, `latency_p99_ms_mean=575.1`,
  `stall_rate_mean=0.0557`, `stall_count_mean=4.33`
- Current: `latency_p95_ms_mean=605.9`, `latency_p99_ms_mean=706.1`,
  `stall_rate_mean=0.0504`, `stall_count_mean=5.33`

Result: latency tail (p95/p99) regressed vs baseline; stall rate slightly
improved but stall count slightly worse. This change does not yet achieve
the desired improvement.

### Next steps
1. Tune the adaptive threshold/cap (e.g., trigger at 60ms, cap at 80ms) or
   restrict bursts to the largest frames only.
2. Consider a frame-size-aware pacing override rather than queue-time only.
3. Re-run the compare to verify latency tail improvements.

## Archive branch

Created branch: `agent/case_1_fix_20260126_231109` at current HEAD.
Note: changes are not committed yet; request a commit if you want the branch
to include these modifications.
