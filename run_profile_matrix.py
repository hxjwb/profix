#!/usr/bin/env python3
"""
Run profix/run.py under multiple video presets and record per-process CPU+memory.

Outputs one JSON per "group" (default: 2 groups), each containing 3 runs:
  - 720p30
  - 1080p30
  - 1080p60

Sampling tries to be high-frequency (default: 0.1s).
It monitors the two peerconnection_localvideo processes:
  - sender: --logname send
  - receiver: --logname recv
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import json
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

try:
    import psutil  # type: ignore
except Exception as e:  # pragma: no cover
    print("ERROR: psutil is required for CPU/mem sampling.", file=sys.stderr)
    print("Install: pip install psutil", file=sys.stderr)
    raise


PRESETS = [
    {"name": "720p30", "width": 1280, "height": 720, "fps": 30},
    {"name": "1080p30", "width": 1920, "height": 1080, "fps": 30},
    {"name": "1080p60", "width": 1920, "height": 1080, "fps": 60},
]


def iso_now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat()


def run_cmd(cmd: List[str], cwd: Optional[Path] = None) -> Tuple[int, str]:
    p = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return p.returncode, p.stdout


def get_git_meta(repo_root: Path) -> Dict[str, Any]:
    meta: Dict[str, Any] = {}
    rc, out = run_cmd(["git", "rev-parse", "HEAD"], cwd=repo_root)
    if rc == 0:
        meta["commit"] = out.strip()
    rc, out = run_cmd(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_root)
    if rc == 0:
        meta["branch"] = out.strip()
    rc, out = run_cmd(["git", "status", "--porcelain"], cwd=repo_root)
    if rc == 0:
        meta["dirty"] = len(out.strip()) > 0
    return meta


def safe_proc_cmdline(p: psutil.Process) -> List[str]:
    try:
        return p.cmdline()
    except Exception:
        return []


def iter_matching_localvideo(
    *,
    created_after_epoch_s: float,
    logname: str,
    port: str = "8989",
) -> List[psutil.Process]:
    out: List[psutil.Process] = []
    for p in psutil.process_iter(attrs=["pid", "name", "create_time"]):
        try:
            ct = float(p.info.get("create_time") or 0.0)
            if ct and ct < created_after_epoch_s:
                continue
            # IMPORTANT: run.py starts commands with shell=True, which spawns a
            # shell wrapper. We must match the *actual* localvideo binary, not sh/bash.
            exe_base = ""
            try:
                exe_base = os.path.basename(p.exe())
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                exe_base = ""

            name = str(p.info.get("name") or "")
            is_localvideo = (name == "peerconnection_localvideo") or (exe_base == "peerconnection_localvideo")
            if not is_localvideo:
                continue

            cmd = safe_proc_cmdline(p)
            joined = " ".join(cmd) if cmd else ""
            # If we can't read cmdline, still accept based on name/exe, but prefer filtering when available.
            if joined:
                if f"--logname {logname}" not in joined:
                    continue
                if f"--port {port}" not in joined:
                    continue
            out.append(p)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    # Prefer newest (in case multiple exist)
    out.sort(key=lambda x: x.create_time() if x.is_running() else 0.0, reverse=True)
    return out


def wait_for_localvideo(
    *,
    created_after_epoch_s: float,
    logname: str,
    timeout_s: float,
    poll_s: float = 0.1,
) -> Optional[psutil.Process]:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        matches = iter_matching_localvideo(
            created_after_epoch_s=created_after_epoch_s,
            logname=logname,
        )
        if matches:
            return matches[0]
        time.sleep(poll_s)
    return None


def summarize_samples(samples: List[Dict[str, Any]]) -> Dict[str, Any]:
    if not samples:
        return {"count": 0}
    cpu = [s["cpu_percent"] for s in samples if s.get("cpu_percent") is not None]
    rss = [s["rss_bytes"] for s in samples if s.get("rss_bytes") is not None]
    def _minmaxavg(xs: List[float]) -> Dict[str, Any]:
        if not xs:
            return {}
        return {
            "min": min(xs),
            "max": max(xs),
            "avg": (sum(xs) / len(xs)),
        }
    return {
        "count": len(samples),
        "cpu_percent": _minmaxavg([float(x) for x in cpu]),
        "rss_bytes": _minmaxavg([float(x) for x in rss]),
        "first_t_rel_s": samples[0].get("t_rel_s"),
        "last_t_rel_s": samples[-1].get("t_rel_s"),
    }


def ensure_test_yuv(
    *,
    path: Path,
    width: int,
    height: int,
    frames: int = 10,
) -> None:
    """
    Create a small I420 .yuv file (width x height) with `frames` frames.
    The sender loops frames, so we don't need a long file.
    """
    if path.exists() and path.stat().st_size > 0:
        return
    path.parent.mkdir(parents=True, exist_ok=True)

    w = int(width)
    h = int(height)
    if w % 2 != 0 or h % 2 != 0:
        raise ValueError("width/height must be even for I420")

    y_size = w * h
    uv_w = w // 2
    uv_h = h // 2
    uv_size = uv_w * uv_h

    with path.open("wb") as f:
        for fi in range(int(frames)):
            # Simple moving luma pattern; chroma constant.
            y_val = (fi * 7) % 256
            u_val = 128
            v_val = 128
            f.write(bytes([y_val]) * y_size)
            f.write(bytes([u_val]) * uv_size)
            f.write(bytes([v_val]) * uv_size)


@dataclasses.dataclass(frozen=True)
class RunConfig:
    preset: Dict[str, Any]
    duration_s: int
    sample_interval_s: float
    run_py: Path
    input_file: str
    logdir: Path


def sample_process(
    proc: psutil.Process,
    *,
    stop_deadline_monotonic_s: float,
    interval_s: float,
) -> List[Dict[str, Any]]:
    samples: List[Dict[str, Any]] = []
    t0 = time.monotonic()

    # Prime cpu_percent measurement.
    try:
        proc.cpu_percent(None)
    except Exception:
        pass

    while time.monotonic() < stop_deadline_monotonic_s:
        now_mono = time.monotonic()
        if now_mono - t0 > 3600:  # safety guard
            break

        row: Dict[str, Any] = {
            "t_wall": iso_now(),
            "t_rel_s": now_mono - t0,
            "pid": proc.pid,
        }
        try:
            row["cpu_percent"] = proc.cpu_percent(None)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            row["cpu_percent"] = None

        try:
            mi = proc.memory_info()
            row["rss_bytes"] = int(mi.rss)
            row["vms_bytes"] = int(mi.vms)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            row["rss_bytes"] = None
            row["vms_bytes"] = None

        samples.append(row)

        # Sleep the remaining time to hit target interval.
        elapsed = time.monotonic() - now_mono
        to_sleep = interval_s - elapsed
        if to_sleep > 0:
            time.sleep(to_sleep)
    return samples


def run_one(cfg: RunConfig) -> Dict[str, Any]:
    cfg.logdir.mkdir(parents=True, exist_ok=True)
    (cfg.logdir / "meta").mkdir(parents=True, exist_ok=True)

    run_py_stdout_path = cfg.logdir / "meta" / "run_py_stdout.txt"

    cmd = [
        sys.executable,
        str(cfg.run_py),
        "--file",
        cfg.input_file,
        "--width",
        str(cfg.preset["width"]),
        "--height",
        str(cfg.preset["height"]),
        "--fps",
        str(cfg.preset["fps"]),
        "--duration",
        str(cfg.duration_s),
        "--logdir",
        str(cfg.logdir),
    ]

    run_start_wall = iso_now()
    run_start_epoch = time.time()
    run_start_mono = time.monotonic()

    # Write run.py output directly to file to avoid stdout pipe blocking.
    run_py_stdout_f = run_py_stdout_path.open("w", encoding="utf-8")
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(cfg.run_py.parent),
            stdout=run_py_stdout_f,
            stderr=subprocess.STDOUT,
            text=True,
        )
    except Exception:
        run_py_stdout_f.close()
        raise

    # Find sender/receiver processes spawned by run.py.
    # They typically appear within a few seconds (receiver first, then sender).
    sender = wait_for_localvideo(
        created_after_epoch_s=run_start_epoch - 2.0,
        logname="send",
        timeout_s=12.0,
    )
    receiver = wait_for_localvideo(
        created_after_epoch_s=run_start_epoch - 2.0,
        logname="recv",
        timeout_s=12.0,
    )

    # Sampling window: start now, stop when run.py likely finishes, with buffer.
    sample_start_mono = time.monotonic()
    stop_deadline = sample_start_mono + float(cfg.duration_s) + 8.0

    sender_samples: List[Dict[str, Any]] = []
    receiver_samples: List[Dict[str, Any]] = []

    def _run_sampler(p: psutil.Process, out_list: List[Dict[str, Any]]) -> None:
        out_list.extend(
            sample_process(
                p,
                stop_deadline_monotonic_s=stop_deadline,
                interval_s=cfg.sample_interval_s,
            )
        )

    threads: List[threading.Thread] = []
    if sender is not None:
        t = threading.Thread(target=_run_sampler, args=(sender, sender_samples), daemon=True)
        threads.append(t)
        t.start()
    if receiver is not None:
        t = threading.Thread(target=_run_sampler, args=(receiver, receiver_samples), daemon=True)
        threads.append(t)
        t.start()

    # Wait for run.py to finish (15s configured + startup/teardown buffer).
    try:
        proc.wait(timeout=float(cfg.duration_s) + 45.0)
        exit_code = int(proc.returncode or 0)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.wait(timeout=10.0)
        except subprocess.TimeoutExpired:
            pass
        exit_code = -1
    finally:
        try:
            run_py_stdout_f.flush()
        finally:
            run_py_stdout_f.close()

    # Ensure samplers stop (they stop by deadline); join briefly for cleanliness.
    for t in threads:
        t.join(timeout=2.0)

    run_end_wall = iso_now()
    run_end_mono = time.monotonic()

    def proc_meta(p: Optional[psutil.Process]) -> Dict[str, Any]:
        if p is None:
            return {"found": False}
        meta: Dict[str, Any] = {"found": True, "pid": p.pid}
        try:
            meta["create_time_epoch_s"] = p.create_time()
        except Exception:
            pass
        meta["cmdline"] = safe_proc_cmdline(p)
        return meta

    return {
        "preset": dict(cfg.preset),
        "command": {"argv": cmd, "cwd": str(cfg.run_py.parent)},
        "timing": {
            "start_wall": run_start_wall,
            "end_wall": run_end_wall,
            "run_py_elapsed_s": run_end_mono - run_start_mono,
            "sampling_started_after_s": sample_start_mono - run_start_mono,
        },
        "artifacts": {
            "logdir": str(cfg.logdir),
            "mah_log": str(cfg.logdir / "mah.log"),
            "stdout_log": str(run_py_stdout_path),
        },
        "run_py": {
            "exit_code": exit_code,
        },
        "processes": {
            "sender": {
                **proc_meta(sender),
                "samples": sender_samples,
                "summary": summarize_samples(sender_samples),
            },
            "receiver": {
                **proc_meta(receiver),
                "samples": receiver_samples,
                "summary": summarize_samples(receiver_samples),
            },
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", type=int, default=2, help="How many groups to run (default: 2).")
    ap.add_argument("--duration", type=int, default=15, help="Duration (seconds) passed to profix/run.py.")
    ap.add_argument("--sample-interval", type=float, default=0.1, help="Sampling interval in seconds.")
    ap.add_argument(
        "--file",
        type=str,
        default="AUTO",
        help=(
            "Passed to profix/run.py --file. If AUTO (default), generate small "
            "per-preset .yuv inputs so runs are self-contained."
        ),
    )
    ap.add_argument(
        "--outdir",
        type=str,
        default="profix/cases",
        help="Base output directory for JSON + per-run logs.",
    )
    ap.add_argument(
        "--run-py",
        type=str,
        default=str(Path(__file__).with_name("run.py")),
        help="Path to profix/run.py",
    )
    args = ap.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    outdir = Path(args.outdir).resolve()
    outdir.mkdir(parents=True, exist_ok=True)

    run_py = Path(args.run_py).resolve()
    if not run_py.exists():
        print(f"ERROR: run.py not found: {run_py}", file=sys.stderr)
        return 2

    host_meta = {
        "created_at": iso_now(),
        "host": {
            "platform": platform.platform(),
            "python": sys.version,
            "cpu_count_logical": os.cpu_count(),
        },
        "git": get_git_meta(repo_root),
        "duration_s": int(args.duration),
        "sample_interval_s": float(args.sample_interval),
        "presets": PRESETS,
    }

    for group_idx in range(1, int(args.groups) + 1):
        group_stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        group_id = f"group_{group_idx}_{group_stamp}"
        group_base = outdir / group_id
        group_base.mkdir(parents=True, exist_ok=True)

        group_json_path = group_base / "results.json"
        results: Dict[str, Any] = {
            "meta": {**host_meta, "group_index": group_idx, "group_id": group_id},
            "runs": [],
        }

        for i, preset in enumerate(PRESETS, start=1):
            run_id = f"run_{i}_{preset['name']}"
            logdir = group_base / run_id / "logs"

            input_file = str(args.file)
            if input_file.upper() == "AUTO":
                input_path = group_base / "inputs" / f"{preset['name']}.yuv"
                ensure_test_yuv(
                    path=input_path,
                    width=int(preset["width"]),
                    height=int(preset["height"]),
                    frames=10,
                )
                input_file = str(input_path)

            cfg = RunConfig(
                preset=preset,
                duration_s=int(args.duration),
                sample_interval_s=float(args.sample_interval),
                run_py=run_py,
                input_file=input_file,
                logdir=logdir,
            )
            run_result = run_one(cfg)

            results["runs"].append({**run_result, "run_id": run_id})

        group_json_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
        print(f"Wrote: {group_json_path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

