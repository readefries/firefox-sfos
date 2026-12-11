import json, socket, sys, time

port = int(sys.argv[1])
urls = sys.argv[2:]
s = socket.create_connection(("127.0.0.1", port))
buf = b""


def read():
    global buf
    while b":" not in buf:
        buf += s.recv(65536)
    n, rest = buf.split(b":", 1)
    n = int(n)
    while len(rest) < n:
        rest += s.recv(65536)
    buf = rest[n:]
    return json.loads(rest[:n])


mid = 0


def call(cmd, params=None):
    global mid
    mid += 1
    m = json.dumps([0, mid, cmd, params or {}]).encode()
    s.sendall(str(len(m)).encode() + b":" + m)
    while True:
        r = read()
        if r[0] == 1 and r[1] == mid:
            return r[2] if r[2] else r[3]


read()
call("WebDriver:NewSession", {"capabilities": {}})
for u in urls:
    call("WebDriver:Navigate", {"url": u})
    time.sleep(3)
    print(u, call("WebDriver:ExecuteScript", {"script": "return [document.title, document.body && document.body.innerText.slice(0,200)]", "args": []}))
call("Marionette:SetContext", {"value": "chrome"})
print(call("WebDriver:ExecuteScript", {"script": "const s=Cc['@mozilla.org/sandbox/sandbox-settings;1'].getService(Ci.mozISandboxSettings); return {level: s.effectiveContentSandboxLevel, pref: Services.prefs.getIntPref('security.sandbox.content.level'), canSandboxContent: Cc['@mozilla.org/sandbox/syscall-reporter;1'] != null};", "args": []}))
