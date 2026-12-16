import sys
sys.argv = ["x", "dbg", "z"]
exec(open("exp05re.py").read().split("CFGS = ")[0])
setpref("widget.wayland.redirect-touch-to-popup", True)
def val(): return run("return document.getElementById('i').value")
def inp(): c = ccen("i"); ptap(c[0], c[1] + 67); time.sleep(2.5)
def var(name, f):
    reset(); e0, l0 = sz(ERR), sz(LOG)
    inp(); typ("ab"); time.sleep(1); v0 = val()
    f(); time.sleep(1)
    inp() if name.endswith("+tap") else None
    typ("cd"); time.sleep(1.5)
    print("%-28s after ab=%r after popup-step+cd=%r front=%s" % (name, v0, val(), front()), flush=True)
    ev, mz = seg(e0, l0)
    print("      kb enter/leave:", [x for x in ev if "wl_keyboard" in x])
def longp(id): tap(*ccen(id), hold=900); time.sleep(2)
var("control (no popup)", lambda: None)
var("ctx on link, tap outside", lambda: (longp("l"), ptap(500, 1750)))
var("ctx on link, hidePopup()", lambda: (longp("l"), ch("document.getElementById('contentAreaContextMenu').hidePopup(); return 1")))
var("ctx on text p, tap outside", lambda: (longp("p"), ptap(500, 1750)))
var("ctx on link, outside +tap", lambda: (longp("l"), ptap(500, 1750)))
var("select open/close, +tap", lambda: (tap(*ccen("s")), time.sleep(2), ptap(500, 1750)))
var("appmenu open/close(btn)", lambda: (tap(*cen("document.getElementById('PanelUI-menu-button')")), time.sleep(2), tap(*cen("document.getElementById('PanelUI-menu-button')"))))
