#!/usr/bin/env python3
# Runs on the phone: inject a press with optional jitter into hyn_ts (/dev/input/event5).
# usage: press.py X Y HOLD_MS [JITTER_PX [STEP_MS]]  (physical pixels, 1032x2272)
# The finger moves JITTER_PX away after 100 ms, then wiggles back and forth every STEP_MS until HOLD_MS.
import fcntl, os, struct, sys, time

DEV = "/dev/input/event5"
EV_SYN, EV_KEY, EV_ABS = 0, 1, 3
ABS_MT_SLOT, ABS_MT_POSITION_X, ABS_MT_POSITION_Y, ABS_MT_TRACKING_ID = 0x2F, 0x35, 0x36, 0x39
BTN_TOUCH = 0x14A


def absinfo(fd, code):
    buf = bytearray(24)
    fcntl.ioctl(fd, (2 << 30) | (24 << 16) | (ord("E") << 8) | (0x40 + code), buf)
    return struct.unpack("iiiiii", bytes(buf))


def ev(fd, t, c, v):
    os.write(fd, struct.pack("llHHi", 0, 0, t, c, v))


x, y, hold = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
jit = int(sys.argv[4]) if len(sys.argv) > 4 else 0
step = int(sys.argv[5]) if len(sys.argv) > 5 else 30
fd = os.open(DEV, os.O_RDWR)
ax, ay = absinfo(fd, ABS_MT_POSITION_X), absinfo(fd, ABS_MT_POSITION_Y)


def pos(dx, dy):
    ev(fd, EV_ABS, ABS_MT_POSITION_X, int((x + dx) * ax[2] / 1032))
    ev(fd, EV_ABS, ABS_MT_POSITION_Y, int((y + dy) * ay[2] / 2272))
    ev(fd, EV_SYN, 0, 0)


ev(fd, EV_ABS, ABS_MT_SLOT, 0)
ev(fd, EV_ABS, ABS_MT_TRACKING_ID, 4243)
ev(fd, EV_KEY, BTN_TOUCH, 1)
pos(0, 0)
t0 = time.time()
sign = 1
while (time.time() - t0) * 1000 < hold:
    time.sleep(step / 1000 if jit and (time.time() - t0) > 0.1 else 0.02)
    if jit and (time.time() - t0) > 0.1:
        pos(sign * jit, 0)
        sign = -sign
ev(fd, EV_ABS, ABS_MT_TRACKING_ID, -1)
ev(fd, EV_KEY, BTN_TOUCH, 0)
ev(fd, EV_SYN, 0, 0)
