#!/usr/bin/env python3
# Runs on the phone: minimal Wayland client (raw protocol) that opens a main window plus a lipstick
# "cover" window (qt_extended_surface CATEGORY=cover, SAILFISH_COVER_WINDOW=__winref:N) to find out
# what lipstick needs from a non-Qt client. Optionally exports no D-Bus actions (no python-dbus).
# usage: wlcover.py [--shell wl|xdg] [--cover-shell wl|xdg] [--size WxH] [--secs N] [--mode plus|grid]
import array, os, socket, struct, sys, time, select, mmap, argparse

ap = argparse.ArgumentParser()
ap.add_argument("--shell", default="wl")
ap.add_argument("--cover-shell", default="wl")
ap.add_argument("--size", default="568x908")
ap.add_argument("--secs", type=float, default=60)
ap.add_argument("--no-cover", action="store_true")
ap.add_argument("--app-id", default="covertest")
ap.add_argument("--mode", default="plus")
args = ap.parse_args()

sock = socket.socket(socket.AF_UNIX)
sock.connect(os.environ.get("WAYLAND_DISPLAY", "/run/display/wayland-0"))
nid = [1]
interfaces = {}


def new():
    nid[0] += 1
    return nid[0]


def s(x):
    b = x.encode() + b"\0"
    return struct.pack("<I", len(b)) + b + b"\0" * (-len(b) % 4)


def arr(b):
    return struct.pack("<I", len(b)) + b + b"\0" * (-len(b) % 4)


def send(oid, op, body=b"", fds=()):
    msg = struct.pack("<II", oid, ((8 + len(body)) << 16) | op) + body
    anc = [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array("i", fds))] if fds else []
    try:
        sock.sendmsg([msg], anc)
    except BrokenPipeError:
        try:
            pump(0.5)
        except SystemExit:
            pass
        raise


def qstr(v):
    b = v.encode("utf-16be")
    return struct.pack(">IBI", 10, 0, len(b)) + b


def qbool(v):
    return struct.pack(">IBB", 1, 0, 1 if v else 0)


def qull(v):
    return struct.pack(">IBQ", 5, 0, v)


def qdouble(v):
    return struct.pack(">IBd", 6, 0, v)


inbuf = b""
globals_ = {}
events = []


def pump(timeout=0.0):
    global inbuf
    r, _, _ = select.select([sock], [], [], timeout)
    if not r:
        return False
    data = sock.recv(65536)
    if not data:
        sys.exit("disconnected")
    inbuf += data
    while len(inbuf) >= 8:
        oid, w = struct.unpack("<II", inbuf[:8])
        size, op = w >> 16, w & 0xFFFF
        if len(inbuf) < size:
            break
        body = inbuf[8:size]
        inbuf = inbuf[size:]
        events.append((oid, op, body))
        handle(oid, op, body)
    return True


done_cbs = set()
ping_pong = {}
visibility = {}
configured = {}


def handle(oid, op, body):
    if oid == 1 and op == 0:
        o, code, n = struct.unpack("<III", body[:12])
        print("PROTOCOL ERROR object=%d code=%d %s" % (o, code, body[12:12 + n - 1].decode()), flush=True)
    elif oid == REG and op == 0:
        name, n = struct.unpack("<II", body[:8])
        iface = body[8:8 + n - 1].decode()
        ver = struct.unpack("<I", body[8 + ((n + 3) & ~3):12 + ((n + 3) & ~3)])[0]
        globals_[iface] = (name, ver)
    elif oid in done_cbs and op == 0:
        done_cbs.discard(oid)
    elif oid in ping_pong:
        kind = ping_pong[oid]
        if kind == "shell" and op == 0:
            send(oid, 0, body[:4])
        elif kind == "wmbase" and op == 0:
            send(oid, 3, body[:4])
        elif kind == "xdgsurf" and op == 0:
            serial = struct.unpack("<I", body[:4])[0]
            send(oid, 4, struct.pack("<I", serial))
            configured[oid] = True
        elif kind == "ext" and op == 0:
            vis = struct.unpack("<i", body[:4])[0]
            print("ext#%d onscreen_visibility(%d)" % (oid, vis), flush=True)
            visibility[oid] = vis
        elif kind == "ext" and op == 1:
            print("ext#%d set_generic_property %r" % (oid, body), flush=True)
        elif kind == "toplevel" and op == 0:
            w, h = struct.unpack("<ii", body[:8])
            print("toplevel#%d configure %dx%d" % (oid, w, h), flush=True)
        elif kind == "toplevel" and op == 1:
            print("toplevel close", flush=True)
            sys.exit(0)
        elif kind == "shellsurf" and op == 1:
            print("shell_surface#%d configure %r" % (oid, struct.unpack("<Iii", body[:12])), flush=True)


def sync():
    cb = new()
    done_cbs.add(cb)
    send(1, 0, struct.pack("<I", cb))
    while cb in done_cbs:
        pump(1.0)


REG = new()
send(1, 1, struct.pack("<I", REG))
sync()


def bind(iface, ver):
    name, sver = globals_[iface]
    ver = min(ver, sver)
    i = new()
    send(REG, 0, struct.pack("<I", name) + s(iface) + struct.pack("<II", ver, i))
    return i


comp = bind("wl_compositor", 3)
shm = bind("wl_shm", 1)
extmgr = bind("qt_surface_extension", 1)
shell = bind("wl_shell", 1) if "wl_shell" in globals_ else None
wmbase = None
if "xdg" in (args.shell, args.cover_shell):
    wmbase = bind("xdg_wm_base", 1)
    ping_pong[wmbase] = "wmbase"
if shell:
    ping_pong[shell] = "shell"


def draw_main(w, h):
    px = bytearray(w * h * 4)
    row = bytes([0x20, 0x20, 0xC0, 0xFF]) * w
    for y in range(h):
        px[y * w * 4:(y + 1) * w * 4] = row
    return px


def fill_rect(px, w, x0, y0, x1, y1, bgra):
    row = bytes(bgra) * (x1 - x0)
    for y in range(y0, y1):
        px[(y * w + x0) * 4:(y * w + x1) * 4] = row


def draw_cover(w, h):
    px = bytearray(w * h * 4)
    fill_rect(px, w, 0, 0, w, h, (0x30, 0x30, 0x30, 0xFF))
    if args.mode == "grid":
        cols = [(0x40, 0x90, 0xE0), (0x40, 0xC0, 0x40), (0xE0, 0x60, 0x40), (0xC0, 0x40, 0xC0), (0x40, 0xC0, 0xC0), (0xE0, 0xC0, 0x40)]
        n = 3
        cell = (w - 40) // n
        for i in range(9):
            x0 = 20 + (i % n) * cell
            y0 = 40 + (i // n) * cell
            c = cols[i % len(cols)]
            fill_rect(px, w, x0 + 10, y0 + 10, x0 + cell - 10, y0 + cell - 10, (c[0], c[1], c[2], 0xFF))
    else:
        cx, cy, t, L = w // 2, h // 2, 30, 120
        fill_rect(px, w, cx - L, cy - t, cx + L, cy + t, (0xFF, 0xFF, 0xFF, 0xFF))
        fill_rect(px, w, cx - t, cy - L, cx + t, cy + L, (0xFF, 0xFF, 0xFF, 0xFF))
    return px


def make_buffer(w, h, px):
    size = w * h * 4
    fd = os.memfd_create("buf")
    os.ftruncate(fd, size)
    m = mmap.mmap(fd, size)
    m[:] = bytes(px)
    pool, buf = new(), new()
    send(shm, 0, struct.pack("<I", pool) + struct.pack("<I", size), fds=[fd])
    send(pool, 0, struct.pack("<IiiiiI", buf, 0, w, h, w * 4, 0))
    return buf, m


def make_window(kind, w, h, px, title, category=None, winid=None, extra=()):
    surf = new()
    send(comp, 0, struct.pack("<I", surf))
    shsurf = new()
    if kind == "wl":
        send(shell, 0, struct.pack("<II", shsurf, surf))
        ping_pong[shsurf] = "shellsurf"
        ext = new()
        send(extmgr, 0, struct.pack("<II", ext, surf))
        ping_pong[ext] = "ext"
        send(shsurf, 8, s(title))
        send(shsurf, 9, s(args.app_id))
        send(shsurf, 3)
        send(ext, 1, struct.pack("<i", 0))
        send(ext, 2, struct.pack("<i", 0))
        props = []
    else:
        xs, tl = new(), new()
        send(wmbase, 2, struct.pack("<II", xs, surf))
        ping_pong[xs] = "xdgsurf"
        send(xs, 1, struct.pack("<I", tl))
        ping_pong[tl] = "toplevel"
        ext = new()
        send(extmgr, 0, struct.pack("<II", ext, surf))
        ping_pong[ext] = "ext"
        send(tl, 2, s(title))
        send(tl, 3, s(args.app_id))
        send(surf, 6)
        while not configured.get(xs):
            pump(1.0)
    prop = lambda k, v: send(ext, 0, s(k) + arr(v))
    if winid is not None:
        prop("WINID", qull(winid))
    if category:
        prop("CATEGORY", qstr(category))
        prop("TRANSPARENT", qbool(False))
    for k, v in extra:
        prop(k, v)
    buf, m = make_buffer(w, h, px)
    send(surf, 1, struct.pack("<Iii", buf, 0, 0))
    send(surf, 2, struct.pack("<iiii", 0, 0, 0x7FFFFFFF, 0x7FFFFFFF))
    send(surf, 6)
    return surf, ext, (buf, m)


MW, MH = 1032, 2272
cw, ch = (int(x) for x in args.size.split("x"))
extra = []
if not args.no_cover:
    extra = [("SAILFISH_COVER_WINDOW", qstr("__winref:2")), ("SAILFISH_HAVE_COVER", qbool(True))]
main = make_window(args.shell, MW, MH, draw_main(MW, MH), "covertest-main", winid=1, extra=extra)
keep = [main]
if not args.no_cover:
    keep.append(make_window(args.cover_shell, cw, ch, draw_cover(cw, ch), "_CoverWindow", category="cover", winid=2))
print("ready", flush=True)
end = time.time() + args.secs
while time.time() < end:
    pump(0.5)
