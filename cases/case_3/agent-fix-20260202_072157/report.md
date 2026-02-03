# Case 3 Stall Fix Report (No 0Hz)

## Scope
- Target: reduce long send-side stalls without using 0Hz mode.
- Data: `profix/cases/case_3/session_0` stall windows + baseline logs.
- Validation: `profix/analyze_prfl_frames.py` (baseline vs latest run).

## Evidence and Diagnosis
- Baseline stall windows show a large send gap–dominant stall:
  - `stall_gap_ms=7557`, `p95_send_gap_ms=786` in `session_0/stall_window_3.txt`.
  - This indicates a sender-side cadence issue rather than decode or network delay.
- Sender log shows encoder queue drops:
  - “Incoming frame dropped due to that the encoder is blocked.”
- `peerconnection_localvideo` always marks the source as screencast (`is_screencast=true`), which sets encoder content type to `kScreenshare` and can activate screen-share specific behaviors not suited for a steady 60fps video file.

## Fixes Applied (No 0Hz)
1. **Disable screenshare mode for local video source**
   - `examples/peerconnection/localvideo/conductor.cc`
   - `m_screencast` changed to `false` so the pipeline uses normal video mode.
2. **Re-enable standard frame dropper**
   - `video/video_stream_encoder.cc`
   - Restored default frame dropper logic to avoid encoder-queue backpressure.
3. **Re-enable congestion-window based frame drop logic**
   - `video/video_stream_encoder.cc`
   - Restored cwnd-based drop interval and target bitrate reduction logic.
4. **Keep 0Hz disabled**
   - `video/frame_cadence_adapter.cc`
   - `IsZeroHertzScreenshareEnabled()` remains `false` per requirement.

## Results (Latest Run Only)
Output: `profix/cases/case_3/agent-fix-20260202_072157/analysis_compare_latest/summary.json`

Baseline vs current (latest run):
- `latency_p50_ms`: **1766 → 1080** (improved)
- `latency_p95_ms`: **1846 → 1257** (improved)
- `stall_duration_ms`: **13500 → 11962** (improved)
- `stall_rate`: **0.620 → 0.593** (improved)
- `stall_count`: **4 → 5** (slightly worse)

Latest stall windows show smaller send gaps:
- `p95_send_gap_ms` drops from **786** (baseline worst case) to **11–132** in `session_3`.
- Remaining stalls are mostly receive-gap dominated.

## Side Effects / Trade-offs
- Turning off screencast mode may reduce some screen-share specific heuristics (e.g., denoising, static-content optimizations). For local video file playback this is expected and desired.
- Frame dropper + cwnd drop can reduce visual smoothness under congestion but prevents long encoder-queue stalls.

## How to Reproduce
1. `ninja -C out/t`
2. `python3 profix/kill_all.py && python3 profix/run.py --file /mnt/md3/xiangjie/youtubevideos/evaluation_video/bathsong_coded.yuv`
3. `python3 profix/get_stall_windows.py --log logs/send_0 --out-dir profix/cases/case_3/session_3`
4. `python3 profix/analyze_prfl_frames.py --input baseline=profix/cases/case_3/baseline_logs --input current=profix/cases/case_3/current_logs_latest --out profix/cases/case_3/analysis_compare_latest`

