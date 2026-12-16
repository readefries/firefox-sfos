#!/usr/bin/env python3
# Run a script body (file) in a Marionette session: clipboard-marionette.py FILE [content|chrome] [PORT]
import json, socket, sys, time


def conn(port):
    for _ in range(60):
        try:
            s = socket.create_connection(("127.0.0.1", port))
            break
        except OSError:
            time.sleep(1)
    else:
        raise SystemExit("no marionette")
    f = s.makefile("rwb", buffering=0)

    def rd():
        n = b""
        while not n.endswith(b":"):
            n += f.read(1)
        k = int(n[:-1])
        b = b""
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


call = conn(int(sys.argv[3]) if len(sys.argv) > 3 else 2828)
call("WebDriver:NewSession", {"capabilities": {}})
call("Marionette:SetContext", {"value": sys.argv[2] if len(sys.argv) > 2 else "chrome"})
print(json.dumps(call("WebDriver:ExecuteScript", {"script": open(sys.argv[1]).read(), "args": [], "newSandbox": True})))
