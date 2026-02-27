
bin_path = "/home/xiangjie/sparkrtc/out/t"
# video_file = "/home/xiangjie/Mahimahi-Test/video/gta6_30_coded.yuv"
w, h = 1920, 1080
fps = 60
# recon_file = "res/recon.yuv"
duration = 120  # seconds


import subprocess
import os
import time

def start_process(cmd, error_log_file=None, stdin_pipe=False):
    stdin = subprocess.PIPE if stdin_pipe else None
    if error_log_file:
        with open(error_log_file, "w") as f:
            return subprocess.Popen(
                cmd,
                shell=True,
                stdin=stdin,
                stderr=f,
                preexec_fn=os.setsid,
            )
    return subprocess.Popen(cmd, shell=True, stdin=stdin, preexec_fn=os.setsid)

def kill_process(process):
    import signal

    if process is None:
        return
    try:
        if process.poll() is not None:
            return
        # Prefer killing the whole process group (run under setsid).
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=5)
    except ProcessLookupError:
        return

# queue_size = 1
if __name__ == "__main__":
    
    
    import argparse
    import json
    from pathlib import Path

    def enable_ip_forward():
        # Required by mm-link. Try without sudo first; then non-interactive sudo.
        cmd = ["sysctl", "-w", "net.ipv4.ip_forward=1"]
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except Exception:
            pass
        try:
            subprocess.run(
                ["sudo", "-n"] + cmd,
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        except Exception:
            return False

    if not enable_ip_forward():
        print("WARNING: failed to enable net.ipv4.ip_forward=1 (mm-link may fail).")

    parser = argparse.ArgumentParser()
    parser.add_argument("--file", type=str, default="config.json", help="Input file for sender localvideo.")
    parser.add_argument("--width", type=int, default=w)
    parser.add_argument("--height", type=int, default=h)
    parser.add_argument("--fps", type=int, default=fps)
    parser.add_argument("--duration", type=int, default=duration, help="Run duration in seconds.")
    parser.add_argument("--logdir", type=str, default="logs", help="Directory to write logs into.")
    args = parser.parse_args()

    video_file = args.file
    w = int(args.width)
    h = int(args.height)
    fps = int(args.fps)
    duration = int(args.duration)
    logdir = Path(args.logdir)
    logdir.mkdir(parents=True, exist_ok=True)
    
    trace_up = "/mnt/md3/xiangjie/Mahimahi-Test/traces/24mbps.t"
    trace_down = "/mnt/md3/xiangjie/ACE_evaluation/mahi_trace/rest-wifi_0.pitree-trace"
    # trace_down = "/mnt/md3/xiangjie/Mahimahi-Test/traces/2mbps.t"
    
    queue_size = 32
    # logsend = "log_send"
    # logrecv = "log_recv"
    recon_dir = logdir / "recon"
    recon_dir.mkdir(parents=True, exist_ok=True)
    recon_file = str(recon_dir / "recon.yuv")
    
    
    
    # end process that occupies the port 8989
    
    # delete mah log
    mah_log = str(logdir / "mah.log")
    try:
        os.remove(mah_log)
    except FileNotFoundError:
        pass
    
    subprocess.run(["fuser", "-k", "8989/tcp"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    # Start the server
    server_cmd = os.path.join(bin_path, 'peerconnection_server --port 8989')
    server_process = start_process(server_cmd)
    
    time.sleep(1)
    
    # Start the clients
    cmd_sender = (
        f"{bin_path}/peerconnection_localvideo --file {video_file} "
        f"--width {w} --height {h} --fps {fps} --logname send --port 8989 "
        f"2>{str(logdir / 'send_stderr.log')} "
    )
    

    cmd_receiver = (
        f"mm-link {trace_up} {trace_down} "
        f"--downlink-log={mah_log} "
        f"--downlink-queue=droptail --downlink-queue-args=packets={queue_size} "
        f"--link-config=/home/xiangjie/sparkrtc/profix/good.conf "
    )  # "--uplink-config=/home/xiangjie/sparkrtc/profix/loss1s.conf"
    # cmd_receiver = "mm-lo dss downlink 0.1"
    # cmd_receiver = "mm-delay 1000"
    rec_process = start_process(cmd_receiver, str(logdir / "receiver_process_debug.log"), stdin_pipe=True)
    
    input_line = f"ifconfig > {str(logdir / 'ifconfig.txt')}\n"
    rec_process.stdin.write(input_line.encode())
    rec_process.stdin.flush()
    
    # # read ifconfig.txt to get the ip address
    # with open("ifconfig.txt", "r") as f:
    #     lines = f.readlines()
    #     for line in lines:
    #         if "inet" in line and "
    
    input_line = (
        f"{bin_path}/peerconnection_localvideo --recon {recon_file} "
        f"--server 100.64.0.1 --logname recv --port 8989 "
        f"2>{str(logdir / 'recv_stderr.log')} &\n"
    )
    print(input_line)
    rec_process.stdin.write(input_line.encode())
    rec_process.stdin.flush()
    
    

    # # receiver first, wait for 200ms
    time.sleep(1)
    sen_process = start_process(cmd_sender, str(logdir / "sender_process_debug.log"))

    time.sleep(3)
    
    # add compete stream
    # COMPETE_FLOW = True
    # if COMPETE_FLOW:
        
    #     input_line = f"python3 sel.py \n"
        
    #     rec_process.stdin.write(input_line.encode())
    #     rec_process.stdin.flush()
    
    time.sleep(duration)
    
    kill_process(server_process)
    # wait for sender to finish
    # sen_process.wait()
    
    
    
    # kill receiver and server processes
    kill_process(rec_process)
    kill_process(server_process)

    print("Test Done!")
    
    # copy logs to /archive/test_name
    # archive = '/mnt/md3/xiangjie/EVA/archive'
    # os.system(f"mkdir -p {archive}/{test_name}")
    # # create a folder of the timestamp
    # timestamp = time.strftime("%Y-%m-%d-%H-%M-%S", time.localtime())
    # os.system(f"mkdir -p {archive}/{test_name}/{timestamp}")
    # os.system(f"cp logs/log_recv_0 {archive}/{test_name}/{timestamp}/")
    # os.system(f"cp logs/log_send_0 {archive}/{test_name}/{timestamp}/")
    # os.system(f"cp logs/mah.log {archive}/{test_name}/{timestamp}/")
    # os.system(f"cp logs/opentime.json {archive}/{test_name}/{timestamp}/")
    # # copy recon yuv to /archive/test_name
    # os.system(f"cp {recon_file} {archive}/{test_name}/{timestamp}/")
    
    # remove {recon_file}

    # os.system(f"x264 --input-res {w}x{h} --fps {fps} --preset ultrafast --crf 15 {recon_file} -o archive/{test_name}/{timestamp}/recon_archive.bin")
    # os.system(f"rm -f {recon_file}")
    
    
    # os.system(f'python3 neweva.py --path archive/{test_name}/{timestamp}')
    
    