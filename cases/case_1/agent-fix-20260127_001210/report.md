## Case 1 Stall Diagnosis & Fix (20260127_001210)

### Phase A — 扫描与结构化
- 样本：`session_0/1/2` 共 7 个 `stall_window_*.txt`
- 统一特征：全部为 `SEND_GAP_DOMINANT`，`loss_packets/nack/rtx` 均为 0
- 统计概要（7 个 stall）：
  - `stall_gap_ms`: 100–126ms
  - `p95_send_gap_ms`: 324–401ms
  - `p95_net_gap_ms`: 147–242ms
  - `p95_recv_gap_ms`: 1–32ms
  - `max_frame_e2e_ms`: 501–615ms

### Phase B — 聚类/相关性
- 结论：卡顿主要由 **发送端 send gap** 驱动，网络/接收侧间隔相对稳定。
- 现象与大帧相关：frame_size_bytes 有明显突增，并伴随 `first_send_ms` 间隔变大。
- 由此推断：编码器短时 overshoot → pacer 排队拉长 → 发送间隙加大 → 端到端卡顿。

### Phase C — 代表性 case（含证据）
#### Case A（最严重 e2e）
文件：`session_0/stall_window_2.txt`
- 窗口摘要（send gap 主导）：
  ```
  [WINDOW_SUMMARY]
  max_frame_e2e_ms=615 ... p95_send_gap_ms=386 p95_net_gap_ms=242 p95_recv_gap_ms=1 ...
  coarse_tags=SEND_GAP_DOMINANT
  ```
- 帧级证据（大帧导致发送跨越 115ms）：
  ```
  9) ... frame_size_bytes=263499 ... first_send_ms=1815911127 last_send_ms=1815911242 ...
  10) ... first_send_ms=1815911242 ...
  ```
  说明：第 9 帧发送跨度 115ms，紧随其后的第 10 帧 `first_send_ms` 被推迟，形成明显 send gap。

#### Case B（最大 send gap 统计）
文件：`session_2/stall_window_3.txt`
- 窗口摘要（send gap 主导）：
  ```
  [WINDOW_SUMMARY]
  max_frame_e2e_ms=550 ... p95_send_gap_ms=401 p95_net_gap_ms=147 p95_recv_gap_ms=1 ...
  coarse_tags=SEND_GAP_DOMINANT
  ```
- 帧级证据（first_send_ms 间隔 91ms）：
  ```
  9) ... frame_size_bytes=109666 ... first_send_ms=1827724805 last_send_ms=1827724896 ...
  10) ... first_send_ms=1827724896 ...
  ```
  说明：大帧导致发送跨度显著扩大，触发 send gap，和粗标签一致。

### Phase D — 修复方案与验证
#### 修复点
目标：更快响应 encoder overshoot，减少 send gap 形成时间。
- 修改 `video/encoder_bitrate_adjuster.h`
  - `kWindowSizeMs`: 3000 → 1500（更快检测短时 overshoot）
  - `kDefaultUtilizationFactor`: 1.2 → 1.1（默认更保守，减少起始阶段队列堆积）

#### 可能副作用
- 码率更保守，可能轻微降低平均/峰值码率。
- p95 latency 可能略波动（更频繁的速率调整带来一定 jitter）。

#### 构建 & 对比测试
- 构建：`ninja -C out/t`（通过）
- 对比脚本：
  ```
  python3 profix/run_simple_compare_safe.py --runs 3 --sleep 5 \
    --out profix/analysis/simple_compare_20260127_001210 \
    --baseline 11bbfede2eb63047be336fc5ebb8854cb467a588 --build --auto-stash
  ```
- 结果（summary.json）：
  - stall_count_mean: 2.33 → 1.67
  - stall_duration_ms_mean: 273.7 → 195.7
  - stall_rate_mean: 0.0220 → 0.0157
  - latency_p50_ms_mean: 35.0 → 24.7
  - latency_p95_ms_mean: 300.1 → 312.0（略升）
  - bitrate_kbps_p95_mean: 21415 → 19250（更保守）

### 结论
该修改通过更快/更保守的 overshoot 响应，降低了 send gap 主导的 stall 频次与持续时间，代价是高分位码率与 p95 延迟略有退化。总体符合“减少卡顿”的目标。
