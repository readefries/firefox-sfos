#!/usr/bin/env python3
"""Reader-view variant. Run ON THE PHONE: headless 361x795 CSS px dev-copy Firefox, measure narrow about pages with the
<=480px CSS present vs removed. Usage: python3 probe_narrow.py OUTDIR [url ...]
Own profile/port, so it does not touch the user's Firefox. Screenshots as PNG in OUTDIR."""
import base64, json, os, socket, subprocess, sys, time

OUT = sys.argv[1]
URLS = ["about:preferences", "about:addons", "about:logins", "about:home"]
HOME = os.path.expanduser("~")
D = HOME + "/ffsfos/firefox"
PROF = HOME + "/ffsfos-ext0917/profile-reader"
PORT = 2850
os.makedirs(OUT, exist_ok=True)
os.makedirs(PROF, exist_ok=True)
open(PROF + "/user.js", "w").write(
    'user_pref("marionette.port", %d);\n'
    'user_pref("dom.meta-viewport.enabled", false);\n'
    'user_pref("layout.css.devPixelsPerPx", "1");\n'
    'user_pref("browser.shell.checkDefaultBrowser", false);\n'
    'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n'
    'user_pref("browser.startup.homepage_override.mstone", "ignore");\n'
    'user_pref("browser.aboutwelcome.enabled", false);\n'
    'user_pref("marionette.prefs.recommended", false);\n'
    'user_pref("browser.newtabpage.activity-stream.testing.shouldInitializeFeeds", true);\n' % PORT)
env = dict(os.environ,
           LD_LIBRARY_PATH=D + "/sfoslib:" + D, XDG_RUNTIME_DIR="/run/user/100000",
           WAYLAND_DISPLAY="/run/display/wayland-0", GDK_BACKEND="wayland", MOZ_ENABLE_WAYLAND="1",
           GTK_PATH=D + "/sfoslib/gtk-3.0", GDK_PIXBUF_MODULE_FILE="/dev/null",
           DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/100000/dbus/user_bus_socket",
           MOZ_HEADLESS="1", MOZ_HEADLESS_WIDTH="361", MOZ_HEADLESS_HEIGHT="795",
           MOZ_DISABLE_CONTENT_SANDBOX="1", MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1")
log = open(OUT + "/firefox.log", "w")
p = subprocess.Popen([D + "/firefox", "--no-remote", "--profile", PROF, "--marionette", "-purgecaches", "about:blank"],
                     env=env, stdout=log, stderr=log, cwd=D)
open(OUT + "/pid", "w").write(str(p.pid))


def conn():
    for _ in range(90):
        try:
            s = socket.create_connection(("127.0.0.1", PORT))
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
            return {"error": r[2]}
        return r[3]
    return call



ART = os.path.join(OUT, "srv")
os.makedirs(ART, exist_ok=True)
open(ART + "/art.html", "w").write("<!DOCTYPE html><html><head><title>Long article</title></head><body><article><h1>Long article</h1>" + "".join("<p>Paragraph %d. The quick brown fox jumps over the lazy dog and keeps running through the readable text of the page so that Readability accepts it.</p>" % i for i in range(30)) + "<pre>" + "x" * 300 + " " + "y" * 120 + "</pre></article></body></html>")
srv = subprocess.Popen([sys.executable, "-m", "http.server", "8088", "--bind", "127.0.0.1"], cwd=ART, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
open(OUT + "/srvpid", "w").write(str(srv.pid))
MEASURE = r"""
const out = {iw: innerWidth, sw: document.documentElement.scrollWidth};
for (const d of document.querySelectorAll(".dropdown")) d.classList.add("open");
for (const q of ["#text-layout-controls", "#color-controls"]) {
  const e = document.querySelector(q); const r = e.getBoundingClientRect();
  out[q] = {left: Math.round(r.left), right: Math.round(r.right), width: Math.round(r.width), clippedRight: r.right > innerWidth};
}
const pre = document.querySelector(".moz-reader-content pre");
if (pre) out.pre = {client: pre.clientWidth, scroll: pre.scrollWidth, overflowX: getComputedStyle(pre).overflowX, ws: getComputedStyle(pre).whiteSpace};
return out;
"""
OFF = r"""
const sh = new CSSStyleSheet();
sh.replaceSync("#text-layout-controls{width:340px!important} #color-controls{width:400px!important} .moz-reader-content pre{overflow-x:visible!important}");
document.adoptedStyleSheets = [sh];
return 1;
"""
call = conn()
call("WebDriver:NewSession", {"capabilities": {}})
res = {}
try:
    for phase in ("on", "off"):
        call("Marionette:SetContext", {"value": "chrome"})
        call("WebDriver:ExecuteScript", {"script": "const gBrowser = Services.wm.getMostRecentWindow('navigator:browser').gBrowser; gBrowser.selectedBrowser.fixupAndLoadURIString(arguments[0], {triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal()}); return 1", "args": ["about:reader?url=http://127.0.0.1:8088/art.html"]})
        call("Marionette:SetContext", {"value": "content"})
        time.sleep(8)
        if phase == "off":
            call("WebDriver:ExecuteScript", {"script": OFF, "args": []})
        res[phase] = call("WebDriver:ExecuteScript", {"script": MEASURE, "args": []})
        shot = call("WebDriver:TakeScreenshot", {"full": False})
        if isinstance(shot, dict) and "value" in shot:
            open("%s/reader-%s.png" % (OUT, phase), "wb").write(base64.b64decode(shot["value"]))
finally:
    json.dump(res, open(OUT + "/result.json", "w"), indent=1)
    print(json.dumps(res, indent=1))
    call("Marionette:Quit", {"flags": ["eForceQuit"]})
    srv.kill()
    time.sleep(3)
    if p.poll() is None:
        print("still running pid", p.pid)
