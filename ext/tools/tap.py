#!/usr/bin/env python3
# Runs on the phone: inject a touch tap into hyn_ts (/dev/input/event5).
# usage: tap.py X Y [hold_ms]   (X,Y in physical screen pixels, 1032x2272)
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


fd = os.open(DEV, os.O_RDWR)
if len(sys.argv) == 1:
    print("x", absinfo(fd, ABS_MT_POSITION_X), "y", absinfo(fd, ABS_MT_POSITION_Y))
    sys.exit()
x, y = int(sys.argv[1]), int(sys.argv[2])
hold = int(sys.argv[3]) if len(sys.argv) > 3 else 60
ax, ay = absinfo(fd, ABS_MT_POSITION_X), absinfo(fd, ABS_MT_POSITION_Y)
rx = int(x * ax[2] / 1032)
ry = int(y * ay[2] / 2272)
ev(fd, EV_ABS, ABS_MT_SLOT, 0)
ev(fd, EV_ABS, ABS_MT_TRACKING_ID, 4242)
ev(fd, EV_ABS, ABS_MT_POSITION_X, rx)
ev(fd, EV_ABS, ABS_MT_POSITION_Y, ry)
ev(fd, EV_KEY, BTN_TOUCH, 1)
ev(fd, EV_SYN, 0, 0)
time.sleep(hold / 1000)
ev(fd, EV_ABS, ABS_MT_TRACKING_ID, -1)
ev(fd, EV_KEY, BTN_TOUCH, 0)
ev(fd, EV_SYN, 0, 0)
