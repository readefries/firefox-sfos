#!/usr/bin/env python3
# Runs on the phone under flock against an already running visible dev copy (dev-ext-run.sh v1, Marionette 2858):
# opens several real popups with widget.wayland.constrain-popups-to-window false/true, records the popup screen rect vs
# the window rect and takes lipstick screenshots (ss-06-*.png in $HOME). See ext/06.
import json, os, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext0108")
sys.path.insert(0, W)
import mnx

TAG = sys.argv[1] if len(sys.argv) > 1 else "v1"
call, run = mnx.conn()


def shot(name):
    p = os.path.expanduser("~/ss-06-%s.png" % name)
    if os.path.exists(p):
        os.remove(p)
    subprocess.run(["sg", "privileged", "-c", "DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket dbus-send --session "
                    "--print-reply --dest=org.nemomobile.lipstick /org/nemomobile/lipstick/screenshot "
                    "org.nemomobile.lipstick.saveScreenshot string:" + p], stdout=subprocess.DEVNULL)


def mark():
    return int(subprocess.run("wc -l < %s/%s.err" % (W, TAG), shell=True, capture_output=True, text=True).stdout.strip())


def lines(a):
    r = subprocess.run("sed -n '%d,$p' %s/%s.err | grep -a 'set_size\\|set_anchor_rect\\|set_constraint\\|xdg_popup.*configure' | cut -c1-150 | head -6" % (a + 1, W, TAG),
                       shell=True, capture_output=True, text=True)
    return r.stdout


def chrome_async(js):
    call("Marionette:SetContext", {"value": "chrome"})
    s = "const done = arguments[arguments.length - 1]; (async () => {" + js + "})().then(done, e => done('ERR ' + e));"
    return call("WebDriver:ExecuteAsyncScript", {"script": s, "args": []})["value"]


FIND = """
const ps = [...document.querySelectorAll('panel, menupopup')].filter(p => p.state == 'open');
return ps.map(p => { const r = p.getOuterScreenRect(); return [p.id || p.localName, r.x, r.y, r.width, r.height]; });
"""

CUSTOM = """const mp = document.createXULElement('menupopup'); mp.id = 'ext0108-popup'; for (let i = 0; i < 12; i++) { const mi = document.createXULElement('menuitem'); mi.setAttribute('label', 'A fairly long menu item label number ' + i); mp.appendChild(mi); }
document.getElementById('mainPopupSet').appendChild(mp); await Promise.race([new Promise(r => { mp.addEventListener('popupshown', r, {once: true}); mp.openPopup(%s, '%s'); }), new Promise(r => setTimeout(r, 4000))]); await new Promise(r => setTimeout(r, 800));"""
OPEN = {
    "appmenu": "PanelUI.show(); await new Promise(r => setTimeout(r, 1500));",
    "extensions": "gUnifiedExtensions.togglePanel(); await new Promise(r => setTimeout(r, 1500));",
    "anchored-menu": CUSTOM % ("document.getElementById('PanelUI-menu-button')", "before_end"),
    "anchored-menu-tl": CUSTOM % ("document.getElementById('nav-bar')", "after_start"),
}
for i, (x, y) in enumerate(((5, 5), (330, 5), (5, 700), (330, 700), (170, 380))):
    OPEN["contentctx@%d,%d" % (x, y)] = ("const m = document.getElementById('contentAreaContextMenu'); await Promise.race([new Promise(r => { m.addEventListener('popupshown', r, {once: true}); "
                                         "m.openPopupAtScreen(%d, %d, true); }), new Promise(r => setTimeout(r, 4000))]); await new Promise(r => setTimeout(r, 800));" % (x, y))

CLOSE = "for (const p of [...document.querySelectorAll('panel, menupopup')].filter(p => p.state != 'closed')) p.hidePopup(); document.getElementById('ext0108-popup')?.remove(); await new Promise(r => setTimeout(r, 800));"

call("Marionette:SetContext", {"value": "content"})
call("WebDriver:Navigate", {"url": "data:text/html,<body style='margin:0'><p>page"})
time.sleep(1)
run("gBrowser.selectedBrowser.focus(); return 1", "chrome")
win = run("return [window.screenX, window.screenY, window.outerWidth, window.outerHeight, window.innerWidth, window.innerHeight, window.devicePixelRatio, window.mozInnerScreenX, window.mozInnerScreenY]", "chrome")
print("window [screenX, screenY, outerW, outerH, innerW, innerH, dpr, mozInnerScreenX, mozInnerScreenY]", win, flush=True)
WW, WH = win[2], win[3]
for pref in (False, True):
    run("Services.prefs.setBoolPref('widget.wayland.constrain-popups-to-window', %s); return 1" % ("true" if pref else "false"), "chrome")
    for name, js in OPEN.items():
        a = mark()
        chrome_async(js)
        rects = run(FIND, "chrome")
        if not rects:
            print("   (menu states: %s)" % run("return [document.getElementById('contentAreaContextMenu').state, document.getElementById('tabContextMenu').state]", "chrome"))
        tag = "%s-%s" % ("on" if pref else "off", name.replace("@", "_").replace(",", "_"))
        shot(tag)
        for r in rects:
            over = {"left": round(min(0, r[1]), 2), "top": round(min(0, r[2]), 2), "right": round(max(0, r[1] + r[3] - WW), 2), "bottom": round(max(0, r[2] + r[4] - WH), 2)}
            print("pref=%s %-18s popup %-24s rect [x,y,w,h]=%s overflow(css px)=%s" % (pref, name, r[0], [round(v, 2) for v in r[1:]], over), flush=True)
        if not rects:
            print("pref=%s %-18s no popup open" % (pref, name), flush=True)
        print(lines(a), end="", flush=True)
        chrome_async(CLOSE)
