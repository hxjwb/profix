

txt = 'stall_window/stall_window_1.txt'
newtxt = 'stall_window/stall_window_1_new.txt'

with open(txt, 'r') as f:
    lines = f.readlines()

with open(newtxt, 'w') as f:
    for line in lines:
        if 'ENCODER_TARGET_RATE' not in line:
            f.write(line)
            