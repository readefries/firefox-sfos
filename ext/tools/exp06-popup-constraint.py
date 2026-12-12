#!/usr/bin/env python3
# Runs on the phone under flock: opens a wide/tall menupopup near the right/bottom window edge with
# widget.wayland.constrain-popups-to-window false and true; logs xdg_positioner/xdg_popup traffic. See ext/06.
import json, os, signal, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext0108")
sys.path.insert(0, W)
import mnx

subprocess.run(["sh", W + "/dev-ext-run.sh", "pp"], env=dict(os.environ, WLDEBUG="1", FTLOG="Widget:5"), cwd=W)
pid = int(open(W + "/pp.pid").read())


def mark():
    return int(subprocess.run("wc -l < %s/pp.err" % W, shell=True, capture_output=True, text=True).stdout.strip())


def lines(a, b):
    r = subprocess.run("sed -n '%d,%dp' %s/pp.err | grep -a 'xdg_positioner\\|xdg_popup' | cut -c1-160" % (a + 1, b, W), shell=True, capture_output=True, text=True)
    return r.stdout


SCRIPT = """
const pref = arguments[0], x = arguments[1], y = arguments[2], n = arguments[3];
Services.prefs.setBoolPref('widget.wayland.constrain-popups-to-window', pref);
const mp = document.createXULElement('menupopup');
mp.id = 'ext0108-popup';
for (let i = 0; i < n; i++) {
  const mi = document.createXULElement('menuitem');
  mi.setAttribute('label', 'A fairly long menu item label number ' + i);
  mp.appendChild(mi);
}
document.getElementById('mainPopupSet').appendChild(mp);
await new Promise(r => { mp.addEventListener('popupshown', r, {once: true}); mp.openPopupAtScreen(x, y, false); });
await new Promise(r => setTimeout(r, 1000));
const r = mp.getOuterScreenRect();
const out = [r.x, r.y, r.width, r.height, window.outerWidth, window.outerHeight, window.screenX, window.screenY];
mp.hidePopup();
await new Promise(r => setTimeout(r, 500));
mp.remove();
return out;
"""

try:
    call, run = mnx.conn()
    time.sleep(6)
    print("window outer WxH css, scale", run("return [window.outerWidth, window.outerHeight, window.devicePixelRatio, Services.prefs.getBoolPref('widget.wayland.constrain-popups-to-window')]", "chrome"), flush=True)
    for label, pref, x, y, n in (("right edge, 6 items", False, 300, 100, 6), ("right edge, 6 items", True, 300, 100, 6),
                                 ("bottom edge, 30 items", False, 20, 600, 30), ("bottom edge, 30 items", True, 20, 600, 30)):
        a = mark()
        call("Marionette:SetContext", {"value": "chrome"})
        js = "const done = arguments[arguments.length - 1]; (async (pref, x, y, n) => { " + SCRIPT.replace("const pref = arguments[0], x = arguments[1], y = arguments[2], n = arguments[3];", "") + " })(%s, %d, %d, %d).then(done, e => done('ERR ' + e));" % ("true" if pref else "false", x, y, n)
        r = call("WebDriver:ExecuteAsyncScript", {"script": js, "args": []})["value"]
        b = mark()
        print("==", label, "pref=%s" % pref, "asked at screen css (%d,%d)" % (x, y), "-> outer rect [x,y,w,h, winW, winH, winX, winY]", json.dumps(r), flush=True)
        print(lines(a, b), flush=True)
finally:
    os.kill(pid, signal.SIGTERM)
    time.sleep(3)
    try:
        os.kill(pid, 0)
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass
