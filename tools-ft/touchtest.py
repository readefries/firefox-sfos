#!/usr/bin/env python3
# Run on the device against a Firefox started with MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 --marionette and touch.html loaded.
import json, sys, time
sys.path.insert(0, ".")
import mn
call = mn.conn()
call("WebDriver:NewSession", {"capabilities": {}})
call("WebDriver:Navigate", {"url": "file:///home/defaultuser/ffsfos-ft/touch.html"})
time.sleep(2)
def content(js):
    return call("WebDriver:ExecuteScript", {"script": js, "args": []})["value"]
call("Marionette:SetContext", {"value": "chrome"})
def chrome(js):
    return call("WebDriver:ExecuteScript", {"script": js, "args": []})["value"]
# Native touch points use screen coordinates; the browser content origin is read from the browser element.
off = chrome("""const b=gBrowser.selectedBrowser.getBoundingClientRect();const w=window;
return [Math.round((b.x+w.mozInnerScreenX-w.mozInnerScreenX)*w.devicePixelRatio+w.mozInnerScreenX*w.devicePixelRatio),
 Math.round((b.y)*w.devicePixelRatio+w.mozInnerScreenY*w.devicePixelRatio), w.devicePixelRatio]""")
print("origin(screen px)", off)
ox, oy, dpr = off
def pt(id, state, x, y):
    chrome("window.windowUtils.sendNativeTouchPoint(%d,%d,%d,%d,1,90,null)" % (id, state, ox + x, oy + y))
    time.sleep(0.02)
CONTACT, REMOVE = 1, 0
def state():
    call("Marionette:SetContext", {"value": "content"})
    r = content("return [document.title, window.scrollY, visualViewport.scale]")
    call("Marionette:SetContext", {"value": "chrome"})
    return r
print("initial", state())
pt(1, CONTACT, 300, 200); time.sleep(0.05); pt(1, REMOVE, 300, 200)
time.sleep(0.5); print("after tap", state())
for i in range(20):
    pt(2, CONTACT, 300, 1500 - i * 40)
pt(2, REMOVE, 300, 700)
time.sleep(1.5); print("after scroll swipe", state())
for i in range(15):
    pt(3, CONTACT, 300 - i * 8, 800 - i * 8); pt(4, CONTACT, 500 + i * 8, 1000 + i * 8)
pt(3, REMOVE, 200, 700); pt(4, REMOVE, 600, 1100)
time.sleep(1.5); print("after pinch", state())
