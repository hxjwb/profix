
import json
import re
from pathlib import Path

base_paths = {
    'bl1': Path('/mnt/md3/xiangjie/profix/bl1'),
    'bl2': Path('/mnt/md3/xiangjie/profix/bl2'),
    'bl3': Path('/mnt/md3/xiangjie/profix/bl3'),
    'bl4': Path('/mnt/md3/xiangjie/profix/bl4'),
}
out_dir = Path('/home/xiangjie/sparkrtc/profix/cases')

TIME_RE = re.compile(r"\[(\d+):(\d+)\]")
SEND_RE = re.compile(r"Prfl_frame_send@(\d+)")
RECV_RE = re.compile(r"Prfl_frame_recv@(\d+)")
BITRATE_RE = re.compile(r"OnBitrateUpdated, bitrate (\d+)")


def parse_time_ms(line: str):
    match = TIME_RE.search(line)
    if not match:
        return None
    return int(match.group(1)) * 1000 + int(match.group(2))


def parse_send_recv(send_path: Path, recv_path: Path):
    send_times = {}
    recv_times = {}

    if send_path.exists():
        for line in send_path.read_text(errors="ignore").splitlines():
            match = SEND_RE.search(line)
            if not match:
                continue
            ts = int(match.group(1))
            t_ms = parse_time_ms(line)
            if t_ms is None:
                continue
            if ts not in send_times or t_ms < send_times[ts]:
                send_times[ts] = t_ms

    if recv_path.exists():
        for line in recv_path.read_text(errors="ignore").splitlines():
            match = RECV_RE.search(line)
            if not match:
                continue
            ts = int(match.group(1))
            t_ms = parse_time_ms(line)
            if t_ms is None:
                continue
            if ts not in recv_times or t_ms < recv_times[ts]:
                recv_times[ts] = t_ms

    return send_times, recv_times


def collect_latency_and_bitrate(root: Path):
    latencies = []
    bitrates_bps = []
    per_pair_counts = {}

    for send_path in sorted(root.rglob('send_0')):
        recv_path = send_path.parent / 'recv_0'
        if recv_path.exists():
            send_times, recv_times = parse_send_recv(send_path, recv_path)
            matched = 0
            for ts, send_ms in send_times.items():
                recv_ms = recv_times.get(ts)
                if recv_ms is None:
                    continue
                latencies.append(recv_ms - send_ms)
                matched += 1
            if matched:
                per_pair_counts[str(send_path.parent)] = matched
        # bitrate from send_0 regardless of recv
        for line in send_path.read_text(errors="ignore").splitlines():
            match = BITRATE_RE.search(line)
            if not match:
                continue
            try:
                bps = int(match.group(1))
            except ValueError:
                continue
            bitrates_bps.append(bps)

    return latencies, bitrates_bps, per_pair_counts


latencies_by_label = {}
bitrates_by_label = {}
pairs_by_label = {}
for label, base in base_paths.items():
    lat, br, pairs = collect_latency_and_bitrate(base)
    latencies_by_label[label] = lat
    bitrates_by_label[label] = br
    pairs_by_label[label] = pairs

# Build CDFs

def cdf(values):
    values = sorted(values)
    y = [(i + 1) / len(values) for i in range(len(values))] if values else []
    return values, y

lat_all = sorted(v for values in latencies_by_label.values() for v in values)
br_all = sorted(v for values in bitrates_by_label.values() for v in values)

lat_all_x, lat_all_y = cdf(lat_all)
lat_cdfs = {label: cdf(values) for label, values in latencies_by_label.items()}

br_all_x, br_all_y = cdf(br_all)
br_cdfs = {label: cdf(values) for label, values in bitrates_by_label.items()}

# Write latency json
lat_json = {
    'sources': {label: str(path) for label, path in base_paths.items()},
    'send_regex': SEND_RE.pattern,
    'recv_regex': RECV_RE.pattern,
    'time_regex': TIME_RE.pattern,
    'count': len(lat_all_x),
    'values_ms': lat_all_x,
    'cdf': {'x_ms': lat_all_x, 'y': lat_all_y},
    'cdfs': {
        label: {'x_ms': x, 'y': y, 'count': len(x), 'label': label}
        for label, (x, y) in lat_cdfs.items()
    },
    'per_pair_counts': pairs_by_label,
}
(out_dir / 'latency_cdf.json').write_text(json.dumps(lat_json, indent=2))

# Write bitrate json
br_json = {
    'sources': {label: str(path) for label, path in base_paths.items()},
    'bitrate_regex': BITRATE_RE.pattern,
    'count': len(br_all_x),
    'values_bps': br_all_x,
    'cdf': {'x_bps': br_all_x, 'y': br_all_y},
    'cdfs': {
        label: {'x_bps': x, 'y': y, 'count': len(x), 'label': label}
        for label, (x, y) in br_cdfs.items()
    },
}
(out_dir / 'bitrate_cdf.json').write_text(json.dumps(br_json, indent=2))

# Plot
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Latency plot (compare)
plt.figure(figsize=(7, 5))
for label, (x, y) in lat_cdfs.items():
    if x:
        plt.plot(x, y, linewidth=1.5, label=label)
plt.xlabel('Latency (ms)')
plt.ylabel('CDF')
plt.title('Per-frame Latency CDF (bl1 vs bl2 vs bl3 vs bl4)')
plt.grid(True, linestyle='--', alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig(out_dir / 'latency_cdf.png', dpi=150)
plt.close()

# Bitrate plot (compare)
plt.figure(figsize=(7, 5))
for label, (x, y) in br_cdfs.items():
    if x:
        plt.plot(x, y, linewidth=1.5, label=label)
plt.xlabel('Bitrate (bps)')
plt.ylabel('CDF')
plt.title('Bitrate CDF (bl1 vs bl2 vs bl3 vs bl4)')
plt.grid(True, linestyle='--', alpha=0.4)
plt.legend()
plt.tight_layout()
plt.savefig(out_dir / 'bitrate_cdf.png', dpi=150)
plt.close()

print('Wrote:', out_dir / 'latency_cdf.json')
print('Wrote:', out_dir / 'latency_cdf.png')
print('Wrote:', out_dir / 'bitrate_cdf.json')
print('Wrote:', out_dir / 'bitrate_cdf.png')
# lat_counts = ' '.join(f\"{label}={len(lat_cdfs[label][0])}\" for label in base_paths)
# br_counts = ' '.join(f\"{label}={len(br_cdfs[label][0])}\" for label in base_paths)
# print(f'Latency counts: {lat_counts} total={len(lat_all_x)}')
# print(f'Bitrate counts: {br_counts} total={len(br_all_x)}')
