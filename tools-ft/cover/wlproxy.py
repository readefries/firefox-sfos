#!/usr/bin/env python3
# Runs on the phone: man-in-the-middle for a Wayland client, logging qt_extended_surface
# generic properties (decoded QVariants) so the lipstick cover protocol can be observed.
# usage: wlproxy.py SOCKET_PATH -- command...   (the command runs with WAYLAND_DISPLAY=SOCKET_PATH)
import array, os, socket, struct, subprocess, sys, select

UP = "/run/display/wayland-0"


def qvariant(b):
    t, null = struct.unpack(">IB", b[:5])
    p = b[5:]
    if t == 1:
        return bool(p[0])
    if t in (2, 3):
        return struct.unpack(">i" if t == 2 else ">I", p[:4])[0]
    if t in (4, 5):
        return struct.unpack(">q" if t == 4 else ">Q", p[:8])[0]
    if t == 6:
        return struct.unpack(">d", p[:8])[0]
    if t == 10:
        n = struct.unpack(">I", p[:4])[0]
        return "str:" + (p[4:4 + n].decode("utf-16be") if n != 0xFFFFFFFF else "")
    return "type%d null=%d raw=%s" % (t, null, b.hex())


class Dir:
    def __init__(self, name):
        self.name, self.buf, self.fds = name, b"", []


def log_msgs(d, st):
    while len(d.buf) >= 8:
        oid, w = struct.unpack("<II", d.buf[:8])
        size, op = w >> 16, w & 0xFFFF
        if size < 8 or len(d.buf) < size:
            return
        body = d.buf[8:size]
        d.buf = d.buf[size:]
        if d.name == "c2s":
            if oid in st["ext"] and op == 0:
                n = struct.unpack("<I", body[:4])[0]
                key = body[4:4 + n - 1].decode()
                off = (4 + n + 3) & ~3
                an = struct.unpack("<I", body[off:off + 4])[0]
                val = body[off + 4:off + 4 + an]
                print("EXT#%d %s = %r (%d bytes: %s)" % (oid, key, qvariant(val), an, val.hex()), flush=True)
            elif oid == st.get("regid") and op == 0:
                v = struct.unpack("<I", body[:4])[0]
                n = struct.unpack("<I", body[4:8])[0]
                name = body[8:8 + n - 1].decode()
                off = 8 + ((n + 3) & ~3)
                nid = struct.unpack("<I", body[off + 4:off + 8])[0]
                if name == "qt_surface_extension":
                    st["extmgr"] = nid
            elif oid == st.get("extmgr") and op == 0:
                nid, sid = struct.unpack("<II", body[:8])
                st["ext"].add(nid)
                print("get_extended_surface ext=%d surface=%d" % (nid, sid), flush=True)
            elif oid == 1 and op == 1:
                st["regid"] = struct.unpack("<I", body[:4])[0]
        elif d.name == "s2c" and oid in st["ext"]:
            print("EVENT ext#%d op=%d %s" % (oid, op, body.hex()), flush=True)


def pump(src, dst, d, st):
    fds = array.array("i")
    data, anc, _, _ = src.recvmsg(65536, socket.CMSG_LEN(32 * 4))
    if not data:
        return False
    for lvl, typ, cd in anc:
        if lvl == socket.SOL_SOCKET and typ == socket.SCM_RIGHTS:
            fds.frombytes(cd[:len(cd) - (len(cd) % 4)])
    d.buf += data
    log_msgs(d, st)
    dst.sendmsg([data], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, fds)] if fds else [])
    return True


def main():
    path = sys.argv[1]
    cmd = sys.argv[sys.argv.index("--") + 1:]
    if os.path.exists(path):
        os.unlink(path)
    ls = socket.socket(socket.AF_UNIX)
    ls.bind(path)
    ls.listen(5)
    env = dict(os.environ, WAYLAND_DISPLAY=path)
    proc = subprocess.Popen(cmd, env=env)
    conns = []
    while proc.poll() is None:
        r, _, _ = select.select([ls] + [c[0] for c in conns] + [c[1] for c in conns], [], [], 0.5)
        for s in r:
            if s is ls:
                cl, _ = ls.accept()
                up = socket.socket(socket.AF_UNIX)
                up.connect(UP)
                conns.append((cl, up, {"ext": set()}, Dir("c2s"), Dir("s2c")))
                continue
            for c in list(conns):
                if s is c[0]:
                    ok = pump(c[0], c[1], c[3], c[2])
                elif s is c[1]:
                    ok = pump(c[1], c[0], c[4], c[2])
                else:
                    continue
                if not ok:
                    conns.remove(c)
                break


main()
