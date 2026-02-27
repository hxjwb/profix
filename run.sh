yuvPath=/mnt/md3/xiangjie/youtubevideos/evaluation_video/bathsong_coded.yuv

# single test
python3 kill_all.py
python3 run.py --file $yuvPath
# rm -rf /home/xiangjie/sparkrtc/profix/stall_window/*
# python3 get_stall_windows.py --out-dir /home/xiangjie/sparkrtc/profix/stall_window
# testName='bl1'$(date +%Y%m%d_%H%M%S)
testName='bl3'
mkdir -p /mnt/md3/xiangjie/profix/$testName
cp logs/send_0 /mnt/md3/xiangjie/profix/$testName/send_0
cp logs/recv_0 /mnt/md3/xiangjie/profix/$testName/recv_0

# single test
python3 kill_all.py
python3 run.py --file $yuvPath
# rm -rf /home/xiangjie/sparkrtc/profix/stall_window/*
# python3 get_stall_windows.py --out-dir /home/xiangjie/sparkrtc/profix/stall_window
# testName='bl1'$(date +%Y%m%d_%H%M%S)
testName='bl4'
mkdir -p /mnt/md3/xiangjie/profix/$testName
cp logs/send_0 /mnt/md3/xiangjie/profix/$testName/send_0
cp logs/recv_0 /mnt/md3/xiangjie/profix/$testName/recv_0

# python3 analyze_prfl_frames.py --input baseline=archive/22true --input current=archive/22false --out /home/xiangjie/sparkrtc/profix/archive/22compare
