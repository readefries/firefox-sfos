#!/usr/bin/env python3
# Minimal Marionette client for the phone: mnx.py [-p port] [-c chrome] 'js statements using return'; port default 2858.
import json, socket, sys, time
def conn(port=2858):
    for _ in range(90):
        try:
            s = socket.create_connection(("127.0.0.1", port)); break
        except OSError:
            time.sleep(1)
    else:
        raise SystemExit("no marionette")
    f = s.makefile("rwb", buffering=0)
    def rd():
        n = b""
        while not n.endswith(b":"):
            n += f.read(1)
        k = int(n[:-1]); b = b""
        while len(b) < k:
            b += f.read(k - len(b))
        return json.loads(b)
    rd()
    i = [0]
    def call(cmd, params=None):
        i[0] += 1
        m = json.dumps([0, i[0], cmd, params or {}]).encode()
        f.write(str(len(m)).encode() + b":" + m)
        r = rd()
        if r[2]:
            raise SystemExit("error: %r" % (r[2],))
        return r[3]
    call("WebDriver:NewSession", {"capabilities": {}})
    def run(js, ctx="content"):
        call("Marionette:SetContext", {"value": ctx})
        return call("WebDriver:ExecuteScript", {"script": js, "args": []})["value"]
    return call, run
if __name__ == "__main__":
    a = sys.argv[1:]
    ctx = "content"
    if a and a[0] == "-c":
        ctx = "chrome"; a = a[1:]
    call, run = conn()
    print(json.dumps(run(a[0], ctx)))
