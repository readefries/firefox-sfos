#!/usr/bin/env python3
# Runs on the phone under flock: innerWidth of internal pages vs a tagless page, window 361 CSS px wide. See ext/08.
import json, os, signal, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext0108")
sys.path.insert(0, W)
import mnx

subprocess.run(["sh", W + "/dev-ext-run.sh", "vp"], env=dict(os.environ), cwd=W)
pid = int(open(W + "/vp.pid").read())
try:
    call, run = mnx.conn()
    time.sleep(6)
    print("prefs", run("return [Services.prefs.getBoolPref('dom.meta-viewport.enabled', null), Services.prefs.getPrefType('dom.meta-viewport.ignore-in-internal-pages'), window.innerWidth]", "chrome"), flush=True)
    for url in ("about:preferences", "about:config", "about:about", "about:blank", "data:text/html,<p>tagless", "data:text/html,<meta name=viewport content='width=device-width'><p>dw"):
        call("Marionette:SetContext", {"value": "content"})
        call("WebDriver:Navigate", {"url": url})
        time.sleep(3)
        print(url, run("return [window.innerWidth, window.visualViewport.width, window.devicePixelRatio, document.documentElement.clientWidth]", "content"), flush=True)
finally:
    os.kill(pid, signal.SIGTERM)
    time.sleep(3)
    try:
        os.kill(pid, 0)
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass
