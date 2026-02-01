yuvPath=/mnt/md3/xiangjie/youtubevideos/evaluation_video/bathsong_coded.yuv

# single test
python3 kill_all.py
python3 run.py --file $yuvPath
rm -rf /home/xiangjie/sparkrtc/profix/stall_window/*
python3 get_stall_windows.py --out-dir /home/xiangjie/sparkrtc/profix/stall_window
# testName='22_false'$(date +%Y%m%d_%H%M%S)
# testName='22true'
# mkdir -p /home/xiangjie/sparkrtc/profix/archive/$testName
# cp logs/send_0 /home/xiangjie/sparkrtc/profix/archive/$testName/send_0
# cp logs/recv_0 /home/xiangjie/sparkrtc/profix/archive/$testName/recv_0

# python3 analyze_prfl_frames.py --input baseline=archive/22true --input current=archive/22false --out /home/xiangjie/sparkrtc/profix/archive/22compare
