import socket, json, sys, base64, time
def conn(port=2838):
    s = socket.create_connection(("127.0.0.1", port)); f = s.makefile("rb")
    def rd():
        n = b""
        while True:
            c = f.read(1)
            if c == b":": break
            n += c
        return json.loads(f.read(int(n)))
    rd()
    mid = [0]
    def cmd(name, params=None):
        mid[0] += 1
        m = json.dumps([0, mid[0], name, params or {}]).encode()
        s.sendall(str(len(m)).encode() + b":" + m)
        r = rd()
        if r[2]: raise Exception(r[2])
        return r[3]
    return cmd
if __name__ == "__main__":
    cmd = conn()
    cmd("WebDriver:NewSession", {"capabilities": {}})
    cmd("Marionette:SetContext", {"value": "chrome"})
    for a in sys.argv[2:]:
        r = cmd("WebDriver:ExecuteScript", {"script": a, "args": []}); print(r)
    r = cmd("WebDriver:TakeScreenshot", {"full": False, "hash": False, "scroll": False})
    open(sys.argv[1], "wb").write(base64.b64decode(r["value"]))
