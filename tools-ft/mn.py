#!/usr/bin/env python3
# Minimal Marionette client: mn.py 'js expression' [content|chrome]
import socket, json, sys, time
def conn():
    for _ in range(60):
        try:
            s = socket.create_connection(("127.0.0.1", 2828)); break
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
    return call
if __name__ == "__main__":
    call = conn()
    call("WebDriver:NewSession", {"capabilities": {}})
    if len(sys.argv) > 2 and sys.argv[2] == "chrome":
        call("Marionette:SetContext", {"value": "chrome"})
    for js in sys.argv[1:2]:
        print(json.dumps(call("WebDriver:ExecuteScript", {"script": "return (" + js + ")", "args": []})))
