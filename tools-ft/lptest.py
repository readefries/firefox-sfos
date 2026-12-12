#!/usr/bin/env python3
# Runs on the phone against a Firefox started by tests/smoke/lp-launch.sh (--marionette, remote allowed):
# long-presses each element of lp-page.html through /dev/input (tap.py) and reports the sheet and selection.
# usage: lptest.py [id ...]   env: LP_DY (default 67, panel y offset), LP_HOLD (ms, default 900), LP_SHOT=dir
import base64, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mn

call = mn.conn()
call("WebDriver:NewSession", {"capabilities": {}})
DY = int(os.environ.get("LP_DY", "67"))
HOLD = os.environ.get("LP_HOLD", "900")
TAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tap.py")


def run(js, ctx):
    call("Marionette:SetContext", {"value": ctx})
    return call("WebDriver:ExecuteScript", {"script": js, "args": []})["value"]


def navigate():
    call("Marionette:SetContext", {"value": "content"})
    call("WebDriver:Navigate", {"url": "file://" + os.path.join(os.path.dirname(os.path.abspath(__file__)), "lp-page.html")})
    time.sleep(1.5)


def point(el):
    run("document.getElementById(%s).scrollIntoView({block: 'center'}); return 1" % json.dumps(el), "content")
    time.sleep(0.5)
    r = run("let r=document.getElementById(%s).getBoundingClientRect();"
            "return [r.x+r.width/2, r.y+(%d||r.height/2), window.devicePixelRatio]" % (json.dumps(el), 15 if el == "text" else 0), "content")
    o = run("const b=gBrowser.selectedBrowser.getBoundingClientRect();"
            "return [(b.x+window.mozInnerScreenX)*window.devicePixelRatio,(b.y+window.mozInnerScreenY)*window.devicePixelRatio]",
            "chrome")
    return int(o[0] + r[0] * r[2]), int(o[1] + r[1] * r[2]) + DY


STATE = """
const m = document.getElementById("contentAreaContextMenu");
const items = [...m.querySelectorAll("menuitem,menu")].filter(e => e.id && e.getBoundingClientRect().height > 0)
  .map(e => e.id.replace("context-", ""));
return {state: m.state, items, tabs: gBrowser.tabs.length};
"""


def press(el):
    run("document.getElementById('contentAreaContextMenu').hidePopup(); return 1", "chrome")
    call("Marionette:SetContext", {"value": "content"})
    call("WebDriver:ExecuteScript", {"script": "getSelection().removeAllRanges()", "args": []})
    x, y = point(el)
    subprocess.run([sys.executable, TAP, str(x), str(y), HOLD], check=True)
    time.sleep(1.2)
    st = run(STATE, "chrome")
    sel = run("return getSelection().toString() || (document.activeElement.value||'').slice(document.activeElement.selectionStart||0, document.activeElement.selectionEnd||0)", "content")
    shot = os.environ.get("LP_SHOT")
    if shot and os.environ.get("LP_SHOT_CLOSED"):
        run("document.getElementById('contentAreaContextMenu').hidePopup(); return 1", "chrome")
        time.sleep(0.7)
    if shot:
        os.makedirs(shot, exist_ok=True)
        call("Marionette:SetContext", {"value": "chrome"})
        data = call("WebDriver:TakeScreenshot", {"full": False})["value"]
        open(os.path.join(shot, el + ".png"), "wb").write(base64.b64decode(data))
    print(el, (x, y), "sel=%r" % sel, json.dumps(st))
    run("document.getElementById('contentAreaContextMenu').hidePopup(); return 1", "chrome")
    time.sleep(0.5)


def drag_handle():
    r = run("let rs=getSelection().getRangeAt(0).getClientRects(); let r=rs[rs.length-1];"
            "return [r.right, r.bottom, window.devicePixelRatio, rs.length]", "content")
    o = run("const b=gBrowser.selectedBrowser.getBoundingClientRect();"
            "return [(b.x+window.mozInnerScreenX)*window.devicePixelRatio,(b.y+window.mozInnerScreenY)*window.devicePixelRatio]",
            "chrome")
    d = r[2]
    x, y = int(o[0] + r[0] * d), int(o[1] + (r[1] + 12) * d) + DY
    before = run("return getSelection().toString()", "content")
    subprocess.run([sys.executable, TAP, str(x), str(y), "100", str(x + int(250 * d / 2.857 * 1)), str(y)], check=True)
    time.sleep(1)
    print("drag handle at", (x, y), "before=%r after=%r" % (before, run("return getSelection().toString()", "content")))


navigate()
if sys.argv[1:] == ["drag"]:
    press("text")
    drag_handle()
    sys.exit()
for el in sys.argv[1:] or ["link", "linkimg", "img", "text", "input", "area", "blank"]:
    press(el)
