#!/usr/bin/env python3
# Runs on the phone under flock against the visible dev copy (dev-ext-run.sh v1, FTLOG=nsWindow:5,WidgetPopup:5): real touches (tap.py, evdev)
# on open popups. 04: tap an app-menu item with widget.wayland.redirect-touch-to-popup false/true. 05: tap inert content of an open panel
# with widget.wayland.keep-popups-on-focus-transfer false/true. See ext/04, ext/05.
import json, os, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext0108")
sys.path.insert(0, W)
import mnx
call, run = mnx.conn()


def setpref(n, v):
    run("Services.prefs.setBoolPref('%s', %s); return 1" % (n, "true" if v else "false"), "chrome")


OFFY = 67  # lipstick status strip: physical y = surface y + 67 (checked against wl_touch.down coordinates)


def tap(x, y, hold=80):
    subprocess.run(["python3", W + "/tap.py", str(int(x)), str(int(y) + OFFY), str(hold)])


def chrome_async(js):
    call("Marionette:SetContext", {"value": "chrome"})
    s = "const done = arguments[arguments.length - 1]; (async () => {" + js + "})().then(done, e => done('ERR ' + e));"
    return call("WebDriver:ExecuteAsyncScript", {"script": s, "args": []})["value"]


def center(sel):
    return run("""const b = %s; const r = b.getBoundingClientRect();
      return [Math.round((window.mozInnerScreenX + r.x + r.width / 2) * window.devicePixelRatio), Math.round((window.mozInnerScreenY + r.y + r.height / 2) * window.devicePixelRatio)];""" % sel, "chrome")


def log_lines(a):
    return subprocess.run("sed -n '%d,$p' %s/v1.moz.log.moz_log | grep -a 'OnTouchEvent\\|RedirectTouch\\|Popup.*Touch\\|FocusOut\\|FocusIn\\|focus_out\\|OnLostFocus\\|Rollup' | cut -c1-190 | head -12" % (a + 1, W),
                          shell=True, capture_output=True, text=True).stdout


def mark():
    return int(subprocess.run("wc -l < %s/v1.moz.log.moz_log" % W, shell=True, capture_output=True, text=True).stdout.strip())


call("Marionette:SetContext", {"value": "content"})
call("WebDriver:Navigate", {"url": "data:text/html,<body style='margin:0' onclick='document.title+=\"C\"'><title>page:</title>page"})
time.sleep(1.5)
run("gBrowser.selectedBrowser.focus(); return 1", "chrome")
print("prefs redirect/keep", run("return ['widget.wayland.redirect-touch-to-popup','widget.wayland.keep-popups-on-focus-transfer'].map(p => Services.prefs.getBoolPref(p))", "chrome"), flush=True)
chrome_async("for (const p of [...document.querySelectorAll('panel, menupopup')].filter(p => p.state != 'closed')) p.hidePopup(); await new Promise(r => setTimeout(r, 800));")
run("for (const t of [...gBrowser.tabs].slice(1)) gBrowser.removeTab(t); return 1", "chrome")
setpref("widget.wayland.keep-popups-on-focus-transfer", True)
for redirect in (False, True, False, True):
    setpref("widget.wayland.redirect-touch-to-popup", redirect)
    chrome_async("PanelUI.show(); await new Promise(r => setTimeout(r, 1500));")
    target = run("return (document.getElementById('appMenu-new-tab-button2') || document.getElementById('appMenu-new-tab-button')).id", "chrome")
    pos = center("document.getElementById('%s')" % target)
    panel = run("const r = document.getElementById('appMenu-popup').getOuterScreenRect(); return [r.x, r.y, r.width, r.height]", "chrome")
    tabs0 = run("return gBrowser.tabs.length", "chrome")
    page0 = run("return document.title", "content")
    a = mark()
    tap(pos[0], pos[1])
    time.sleep(2)
    tabs1 = run("return gBrowser.tabs.length", "chrome")
    st = run("return document.getElementById('appMenu-popup').state", "chrome")
    page1 = run("return document.title", "content")
    print("04 redirect=%s: appmenu rect %s, tap on #%s at surface px %s -> tabs %d->%d, appmenu state %s, page title %r->%r" % (redirect, [round(v, 1) for v in panel], target, pos, tabs0, tabs1, st, page0, page1), flush=True)
    print(log_lines(a), end="", flush=True)
    run("for (const t of [...gBrowser.tabs].slice(1)) gBrowser.removeTab(t); return 1", "chrome")
    chrome_async("const p = document.getElementById('appMenu-popup'); if (p.state != 'closed') p.hidePopup(); await new Promise(r => setTimeout(r, 800));")
    call("Marionette:SetContext", {"value": "content"})
    call("WebDriver:Navigate", {"url": "data:text/html,<body style='margin:0' onclick='document.title+=\"C\"'><title>page:</title>page"})
    time.sleep(1)

OPEN = """const pn = document.createXULElement('panel'); pn.id = 'ext0405-panel'; pn.setAttribute('type', 'arrow');
const l = document.createXULElement('label'); l.id = 'ext0405-label'; l.setAttribute('value', 'Inert panel text, tap me'); l.style.padding = '30px';
pn.appendChild(l); document.getElementById('mainPopupSet').appendChild(pn);
await new Promise(r => { pn.addEventListener('popupshown', r, {once: true}); pn.openPopup(document.getElementById('PanelUI-menu-button'), 'before_end'); }); await new Promise(r => setTimeout(r, 1000));"""
setpref("widget.wayland.redirect-touch-to-popup", True)
for keep in (False, True, False, True):
    setpref("widget.wayland.keep-popups-on-focus-transfer", keep)
    chrome_async(OPEN)
    pos = center("document.getElementById('ext0405-label')")
    st0 = run("return document.getElementById('ext0405-panel').state", "chrome")
    a = mark()
    tap(pos[0], pos[1])
    time.sleep(2)
    st1 = run("return document.getElementById('ext0405-panel').state", "chrome")
    print("05 keep-popups=%s: tap on inert label at surface px %s: panel state %s -> %s" % (keep, pos, st0, st1), flush=True)
    print(log_lines(a), end="", flush=True)
    chrome_async("const p = document.getElementById('ext0405-panel'); if (p.state != 'closed') p.hidePopup(); await new Promise(r => setTimeout(r, 600)); p.remove();")
