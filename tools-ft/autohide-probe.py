#!/usr/bin/env python3
# Runs on the phone next to mn.py: autohide-probe.py [scrollBy-dy ...]
# Scrolls the content by each dy (waiting 1 s after each) and prints the autohide state and sizes.
import json, sys, time
sys.path.insert(0, ".")
import mn

call = mn.conn()
call("WebDriver:NewSession", {"capabilities": {}})
call("Marionette:SetContext", {"value": "chrome"})


def js(s):
    return call("WebDriver:ExecuteScript", {"script": s, "args": []})["value"]


STATE = """return {state: document.documentElement.getAttribute("phone-autohide"),
  win: [innerWidth, innerHeight], content: gBrowser.selectedBrowser.getBoundingClientRect().height,
  toolbox: document.getElementById("navigator-toolbox").getBoundingClientRect().top,
  handle: !!document.getElementById("phone-autohide-handle") && getComputedStyle(document.getElementById("phone-autohide-handle")).display}"""
SCROLL = """gBrowser.selectedBrowser.browsingContext.currentWindowGlobal; return 1"""
print(json.dumps(js(STATE)))
for dy in sys.argv[1:]:
    call("Marionette:SetContext", {"value": "content"})
    call("WebDriver:ExecuteScript", {"script": "window.scrollBy(0, %s); return scrollY" % dy, "args": []})
    call("Marionette:SetContext", {"value": "chrome"})
    time.sleep(1)
    print(dy, json.dumps(js(STATE)))
