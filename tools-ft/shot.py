#!/usr/bin/env python3
# shot.py out.png: screenshot of the browser window (chrome and content) through Marionette on 127.0.0.1:2828.
import base64, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mn

JS = """
const w = window.innerWidth, h = window.innerHeight;
const c = document.createElementNS("http://www.w3.org/1999/xhtml", "canvas");
c.width = w; c.height = h;
c.getContext("2d").drawWindow(window, 0, 0, w, h, "white");
return c.toDataURL("image/png");
"""

call = mn.conn()
call("WebDriver:NewSession", {"capabilities": {}})
call("Marionette:SetContext", {"value": "chrome"})
url = call("WebDriver:ExecuteScript", {"script": JS, "args": []})["value"]
open(sys.argv[1], "wb").write(base64.b64decode(url.split(",", 1)[1]))
