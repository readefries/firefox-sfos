#!/usr/bin/env python3
# Runs on the phone under flock against the visible dev copy (dev-ext-run.sh v1): innerWidth of internal pages and web pages
# with dom.meta-viewport.ignore-in-internal-pages false/true. See ext/08.
import os, sys, time
sys.path.insert(0, os.path.expanduser("~/ffsfos-ext0108"))
import mnx
call, run = mnx.conn()
print("window", run("return [window.outerWidth, window.innerWidth, window.devicePixelRatio, Services.prefs.getBoolPref('dom.meta-viewport.enabled'), Services.prefs.getPrefType('dom.meta-viewport.ignore-in-internal-pages')]", "chrome"), flush=True)
URLS = ["about:preferences", "about:addons", "about:logins", "about:reader?url=https%3A%2F%2Fexample.com%2F", "about:config", "about:blank",
        "data:text/html,<p>tagless", "data:text/html,<meta name=viewport content='width=device-width'><p>device-width",
        "data:text/html,<meta name=viewport content='width=800'><p>width800", "https://example.com/", "https://www.mozilla.org/en-US/"]
for pref in (False, True):
    run("Services.prefs.setBoolPref('dom.meta-viewport.ignore-in-internal-pages', %s); return 1" % ("true" if pref else "false"), "chrome")
    for url in URLS:
        call("Marionette:SetContext", {"value": "content"})
        try:
            call("WebDriver:Navigate", {"url": url})
        except SystemExit as e:
            print("pref=%s %s nav error %s" % (pref, url, e), flush=True)
        time.sleep(3)
        r = run("return [window.innerWidth, window.visualViewport.width, document.documentElement.clientWidth, document.documentElement.scrollWidth, location.href.slice(0, 60)]", "content")
        print("pref=%s %-62s [innerWidth, vv.width, clientWidth, scrollWidth, href] = %s" % (pref, url[:62], r), flush=True)
