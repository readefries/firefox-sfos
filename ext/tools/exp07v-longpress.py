#!/usr/bin/env python3
# Runs on the phone under flock against the visible dev copy (dev-ext-run.sh v1): real touch long-press (evdev injection with tap.py into
# the touchscreen node, event5) on a test page, apz.longtap_contextmenu.enabled false/true. T=touchstart P=pointerdown C=click X=contextmenu. See ext/07.
import os, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext0108")
sys.path.insert(0, W)
import mnx
call, run = mnx.conn()
PAGE = ("data:text/html,<meta name=viewport content='width=device-width'><body style='margin:0;height:100vh;background:%23def' ontouchstart='document.title+=\"T\"' "
        "onpointerdown='document.title+=\"P\"' onclick='document.title+=\"C\"' oncontextmenu='document.title+=\"X\"'><title>log:</title>touch me<p>some text to long press")
print("prefs", run("return [Services.prefs.getBoolPref('apz.longtap_contextmenu.enabled', null), Services.prefs.getIntPref('ui.click_hold_context_menus.delay', -1), Services.prefs.getIntPref('apz.long_tap.delay', -1)]", "chrome"))
for pref in (False, True, False, True):
    run("Services.prefs.setBoolPref('apz.longtap_contextmenu.enabled', %s); return 1" % ("true" if pref else "false"), "chrome")
    for hold in (80, 1500):
        call("Marionette:SetContext", {"value": "content"})
        call("WebDriver:Navigate", {"url": PAGE})
        time.sleep(1.5)
        run("gBrowser.selectedBrowser.focus(); return 1", "chrome")
        subprocess.run(["python3", W + "/tap.py", "516", "400", str(hold)])
        time.sleep(1.5)
        popups = run("return [...document.querySelectorAll('menupopup')].filter(p => p.state == 'open').map(p => p.id)", "chrome")
        print("apz.longtap_contextmenu.enabled=%s hold=%dms -> events %r, open chrome menus %s" % (pref, hold, run("return document.title", "content"), popups), flush=True)
        run("for (const p of document.querySelectorAll('menupopup')) if (p.state != 'closed') p.hidePopup(); return 1", "chrome")
        time.sleep(0.8)
