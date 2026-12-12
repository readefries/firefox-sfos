#!/usr/bin/env python3
# Runs on the phone under flock against the visible dev copy (dev-ext-run.sh v1): <select> dropdown rects with
# widget.wayland.constrain-popups-to-window false/true at several page positions. See ext/06.
import os, subprocess, sys, time
sys.path.insert(0, os.path.expanduser("~/ffsfos-ext0108"))
import mnx
call, run = mnx.conn()
PAGE = ("data:text/html,<body style='margin:0;height:3000px'>" + "".join(
    "<select id=s%d style='position:absolute;left:%dpx;top:%dpx;width:120px;font-size:16px'>%s</select>" % (i, x, y, "".join("<option>option %d long label text</option>" % k for k in range(40)))
    for i, (x, y) in enumerate(((2, 20), (230, 20), (2, 300), (230, 300), (2, 560), (230, 560))))) 
call("Marionette:SetContext", {"value": "content"})
call("WebDriver:Navigate", {"url": PAGE})
time.sleep(2)
run("gBrowser.selectedBrowser.focus(); return 1", "chrome")
win = run("return [window.outerWidth, window.outerHeight]", "chrome")
for pref in (False, True):
    run("Services.prefs.setBoolPref('widget.wayland.constrain-popups-to-window', %s); return 1" % ("true" if pref else "false"), "chrome")
    for i in range(6):
        call("Marionette:SetContext", {"value": "content"})
        r = run("const r = document.getElementById('s%d').getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2]" % i, "content")
        el = call("WebDriver:FindElement", {"using": "css selector", "value": "#s%d" % i})["value"]
        call("WebDriver:ElementClick", {"id": list(el.values())[0]})
        time.sleep(1.5)
        res = run("""const ps = [...document.querySelectorAll('panel, menupopup')].filter(p => p.state == 'open');
          const out = ps.map(p => { const q = p.getOuterScreenRect(); return [p.id || p.localName, q.x, q.y, q.width, q.height]; });
          for (const p of ps) p.hidePopup(); return out;""", "chrome")
        time.sleep(0.8)
        print("pref=%s select#%d at page (%d,%d) -> %s window %s" % (pref, i, r[0], r[1], [[q[0]] + [round(v, 2) for v in q[1:]] for q in res] if isinstance(res, list) else res, win), flush=True)
