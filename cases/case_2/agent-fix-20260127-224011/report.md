Report: case_2 stall fix

Scope
- Sessions analyzed: `session_0/stall_window_1.txt`, `session_1/stall_window_1.txt`
- Fix location: `modules/video_coding/nack_requester.{h,cc}`
- Test output: `profix/cases/case_2/agent-fix-20260127-224011`

Phase A/B: macro traits
- Both stalls show no packet loss reported, but missing frame delivery with high net gap.
- `session_0`: stall_gap 129 ms, p95_net_gap 128 ms, 2 frames missing recv.
- `session_1`: stall_gap 118 ms, p95_net_gap 130 ms, 1 frame missing recv.

Phase C: representative stall evidence
session_0 (stall around rtp_ts 3226760405)
```24:32:profix/cases/case_2/session_0/stall_window_1.txt
18) rtp_ts=3226754105 frame_type=delta frame_size_bytes=12630 packets_expected=14 enc_end_ms=1909939557 first_send_ms=1909939558 last_send_ms=1909939565 first_recv_ms=1909939653 last_recv_ms=1909939661 deliver_to_decoder_ms=1909939681 decode_end_ms=1909939683 decode_time_ms=2 packets_received=14 packets_lost=0 packets_recovered_rtx=0 packets_recovered_fec=0
19) rtp_ts=3226757255 frame_type=delta frame_size_bytes=16954 packets_expected=18 enc_end_ms=1909939592 first_send_ms=1909939593 last_send_ms=1909939602 first_recv_ms=1909939688 last_recv_ms=1909939690 deliver_to_decoder_ms=1909939709 decode_end_ms=1909939712 decode_time_ms=3 packets_received=2 packets_lost=-1 packets_recovered_rtx=0 packets_recovered_fec=0
20) rtp_ts=3226760405 frame_type=delta frame_size_bytes=36507 packets_expected=37 enc_end_ms=1909939628 first_send_ms=1909939629 last_send_ms=1909939649 first_recv_ms=-1 last_recv_ms=-1 deliver_to_decoder_ms=-1 decode_end_ms=-1 decode_time_ms=6 packets_received=-1 packets_lost=-1 packets_recovered_rtx=3 packets_recovered_fec=0
21) rtp_ts=3226763555 frame_type=delta frame_size_bytes=40043 packets_expected=39 enc_end_ms=1909939664 first_send_ms=1909939665 last_send_ms=1909939697 first_recv_ms=-1 last_recv_ms=-1 deliver_to_decoder_ms=-1 decode_end_ms=-1 decode_time_ms=6 packets_received=-1 packets_lost=-1 packets_recovered_rtx=14 packets_recovered_fec=0
22) rtp_ts=3226766705 frame_type=delta frame_size_bytes=51704 packets_expected=48 enc_end_ms=1909939699 first_send_ms=1909939700 last_send_ms=1909939731 first_recv_ms=1909939797 last_recv_ms=1909939826 deliver_to_decoder_ms=1909939826 decode_end_ms=1909939834 decode_time_ms=8 packets_received=26 packets_lost=-1 packets_recovered_rtx=3 packets_recovered_fec=0
```
RTX repairs show failed/mixed outcomes and late arrivals, matching missing frame delivery.
```995:1002:profix/cases/case_2/session_0/stall_window_1.txt
[REPAIR_DIGEST]
1) repair_id=1 type=RTX_BATCH target_frame_ts=3226760405 target_seqs=15001,15002,15003 target_seq_count=3 repair_packet_seqs=19184,19185,19186 repair_packet_count=3 nack_request_ms=1909939650 repair_first_send_ms=1909939650 repair_last_send_ms=1909939652 repair_first_recv_ms=-1 repair_last_recv_ms=-1 duration_ms=-1 recovered_seqs=- recovered_seq_count=0 too_late_seqs=- too_late_seq_count=0 failed_seqs=15001,15002,15003 failed_seq_count=3 outcome=FAILED
2) repair_id=2 type=RTX_BATCH target_frame_ts=0 target_seqs=15001,15002,15005,15006,15007,15008,15012,15018,15024,15025 target_seq_count=20 repair_packet_seqs=19187,19188,19189 repair_packet_count=20 nack_request_ms=1909939681 repair_first_send_ms=1909939681 repair_last_send_ms=1909939694 repair_first_recv_ms=-1 repair_last_recv_ms=-1 duration_ms=-1 recovered_seqs=- recovered_seq_count=0 too_late_seqs=- too_late_seq_count=0 failed_seqs=15001,15002,15005,15006,15007,15008,15012,15018,15024,15025 failed_seq_count=20 outcome=FAILED
```

session_1 (stall around rtp_ts 2587684608)
```26:31:profix/cases/case_2/session_1/stall_window_1.txt
17) rtp_ts=2587675158 frame_type=delta frame_size_bytes=10845 packets_expected=13 enc_end_ms=1910830517 first_send_ms=1910830518 last_send_ms=1910830523 first_recv_ms=1910830613 last_recv_ms=1910830619 deliver_to_decoder_ms=1910830642 decode_end_ms=1910830645 decode_time_ms=3 packets_received=13 packets_lost=0 packets_recovered_rtx=0 packets_recovered_fec=0
18) rtp_ts=2587678308 frame_type=delta frame_size_bytes=10397 packets_expected=12 enc_end_ms=1910830552 first_send_ms=1910830553 last_send_ms=1910830558 first_recv_ms=1910830648 last_recv_ms=1910830654 deliver_to_decoder_ms=1910830678 decode_end_ms=1910830680 decode_time_ms=2 packets_received=12 packets_lost=0 packets_recovered_rtx=0 packets_recovered_fec=0
19) rtp_ts=2587681458 frame_type=delta frame_size_bytes=14978 packets_expected=16 enc_end_ms=1910830587 first_send_ms=1910830588 last_send_ms=1910830596 first_recv_ms=1910830684 last_recv_ms=1910830692 deliver_to_decoder_ms=1910830713 decode_end_ms=1910830716 decode_time_ms=3 packets_received=16 packets_lost=0 packets_recovered_rtx=0 packets_recovered_fec=0
20) rtp_ts=2587684608 frame_type=delta frame_size_bytes=27819 packets_expected=28 enc_end_ms=1910830622 first_send_ms=1910830623 last_send_ms=1910830636 first_recv_ms=-1 last_recv_ms=-1 deliver_to_decoder_ms=-1 decode_end_ms=-1 decode_time_ms=4 packets_received=-1 packets_lost=-1 packets_recovered_rtx=5 packets_recovered_fec=0
21) rtp_ts=2587687758 frame_type=delta frame_size_bytes=36094 packets_expected=35 enc_end_ms=1910830658 first_send_ms=1910830659 last_send_ms=1910830678 first_recv_ms=1910830757 last_recv_ms=1910830774 deliver_to_decoder_ms=1910830794 decode_end_ms=1910830799 decode_time_ms=5 packets_received=17 packets_lost=-1 packets_recovered_rtx=4 packets_recovered_fec=0
```
RTX repair batches again fail or arrive too late for some sequences.
```1011:1016:profix/cases/case_2/session_1/stall_window_1.txt
[REPAIR_DIGEST]
1) repair_id=1 type=RTX_BATCH target_frame_ts=2587684608 target_seqs=22341,22342,22346 target_seq_count=3 repair_packet_seqs=22028,22029,22030 repair_packet_count=3 nack_request_ms=1910830644 repair_first_send_ms=1910830644 repair_last_send_ms=1910830646 repair_first_recv_ms=-1 repair_last_recv_ms=-1 duration_ms=-1 recovered_seqs=- recovered_seq_count=0 too_late_seqs=- too_late_seq_count=0 failed_seqs=22341,22342,22346 failed_seq_count=3 outcome=FAILED
2) repair_id=2 type=RTX_BATCH target_frame_ts=0 target_seqs=22333,22334,22335,22338,22344,22360,22361,22362,22363,22364 target_seq_count=12 repair_packet_seqs=22031,22032,22033 repair_packet_count=12 nack_request_ms=1910830672 repair_first_send_ms=1910830672 repair_last_send_ms=1910830681 repair_first_recv_ms=1910830768 repair_last_recv_ms=1910830776 duration_ms=104 recovered_seqs=22333,22334,22338,22360,22362 recovered_seq_count=5 too_late_seqs=- too_late_seq_count=0 failed_seqs=22335,22344,22361,22363,22364,22367,22372 failed_seq_count=7 outcome=MIXED
```

Diagnosis
- Stalls are driven by delayed or missing frame packets and RTX batches that do not arrive before decode deadlines.
- NACK/RTX attempts persist even when recovery is already too late, so playback waits on unrecoverable frames, prolonging stall.

Fix
- Introduce an early keyframe request path when a packet has been NACKed multiple times and is older than a 2x RTT (clamped) threshold.
- This cuts off unrecoverable NACKs sooner, allowing the receiver to recover with a fresh keyframe rather than waiting on late repairs.
```298:336:modules/video_coding/nack_requester.cc
std::vector<uint16_t> NackRequester::GetNackBatch(NackFilterOptions options) {
  // Called on worker_thread_.

  bool consider_seq_num = options != kTimeOnly;
  bool consider_timestamp = options != kSeqNumOnly;
  Timestamp now = clock_->CurrentTime();
  std::vector<uint16_t> nack_batch;
  auto it = nack_list_.begin();
  while (it != nack_list_.end()) {
    const TimeDelta packet_age = now - it->second.created_at_time;
    const TimeDelta keyframe_delay =
        std::max(kMinKeyframeRequestDelay, rtt_ * 2);
    if (it->second.retries >= kEarlyKeyframeNackRetries &&
        packet_age >= keyframe_delay) {
      if (now - last_keyframe_request_time_ >= kMinKeyframeRequestInterval) {
        keyframe_request_sender_->RequestKeyFrame();
        last_keyframe_request_time_ = now;
      }
      it = nack_list_.erase(it);
      continue;
    }
    bool delay_timed_out = now - it->second.created_at_time >= send_nack_delay_;
    bool nack_on_rtt_passed = now - it->second.sent_at_time >= rtt_;
    bool nack_on_seq_num_passed =
        it->second.sent_at_time.IsInfinite() &&
        AheadOrAt(newest_seq_num_, it->second.send_at_seq_num);
```

Potential side effects
- More frequent keyframe requests under heavy loss/jitter, which can increase bitrate spikes.
- Slightly reduced NACK persistence might lower recovery for rare late-but-usable packets.

Tests
- Build: `ninja -C out/t`
- Compare run: `python3 profix/run_simple_compare_safe.py --out profix/cases/case_2/agent-fix-20260127-224011 --runs 2 --build`
- Analysis: `python3 profix/analyze_prfl_frames.py --input current=profix/cases/case_2/agent-fix-20260127-224011/current --out profix/cases/case_2/agent-fix-20260127-224011/analysis`
- Analysis summary (current only): `analysis/summary.json` shows stall_count_mean=2 and stall_duration_ms_mean=3259.5.

Artifacts
- Analysis output: `profix/cases/case_2/agent-fix-20260127-224011/analysis/`
