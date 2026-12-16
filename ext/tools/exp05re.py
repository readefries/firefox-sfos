#!/usr/bin/env python3
# Runs on the phone against a build started by exp05re-run.sh <tag> (tag from argv[1]): popup-by-touch scenarios (a)-(e) under every
# combination of widget.wayland.redirect-touch-to-popup (ext/04) and widget.wayland.keep-popups-on-focus-transfer (ext/05).
# Real touches (tap.py -> /dev/input/event5), OSK typing by tapping the maliit keys, wl_keyboard/xdg_popup events from WAYLAND_DEBUG.
import os, re, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext05re")
sys.path.insert(0, W)
import mnx
TAG = sys.argv[1]
ONLY = sys.argv[2] if len(sys.argv) > 2 else "abcde"
call, run = mnx.conn()
ERR, LOG = "%s/%s.err" % (W, TAG), "%s/%s.moz.log.moz_log" % (W, TAG)
PAGE = ("data:text/html,<meta name=viewport content=\"width=device-width\"><body style=\"margin:0;font-size:24px\">"
        "<input id=i style=\"width:80%25;font-size:24px\"><br><a id=l href=\"data:text/html,linked\">link text here</a><br>"
        "<select id=s style=\"font-size:24px\"><option>one<option>two<option>three<option>four</select><p id=p>hello world</p><title>page</title>")
EV = re.compile(r"wl_keyboard#\d+\.(enter|leave)|xdg_popup#\d+\.popup_done|get_popup|xdg_popup#\d+\.destroy|wl_touch#\d+\.(down|up)\(|wl_pointer#\d+\.(enter|leave|button)")
MZ = re.compile(r"RedirectTouch|FocusOut|FocusIn|OnLostFocus|OnContainerFocus|Rollup|focus", re.I)
OSK = {}
for k, (x, y, s) in {"qwertyuiop": (52, 1645, 103.1), "asdfghjkl": (103, 1815, 103.1), "zxcvbnm": (206, 1985, 103.1)}.items():
    for i, c in enumerate(k):
        OSK[c] = (x + i * s, y)
OSK[" "] = (516, 2160)
out = []


def P(*a):
    s = " ".join(str(x) for x in a); out.append(s); print(s, flush=True)


class Lost(Exception):
    pass


def front():
    # True while our toplevel owns wl_keyboard focus (last enter/leave in the Wayland log)
    last = None
    with open(ERR, "rb") as f:
        for l in f:
            m = re.search(rb"wl_keyboard#\d+\.(enter|leave)", l)
            if m:
                last = m.group(1)
    return last == b"enter"


def ptap(x, y, hold=80):
    if not front():
        raise Lost("another app has keyboard focus/foreground")
    subprocess.run(["python3", W + "/tap.py", str(int(x)), str(int(y)), str(hold)])


def tap(x, y, hold=80):
    ptap(x, y + 67, hold)


def typ(s):
    for c in s:
        ptap(*OSK[c], hold=60); time.sleep(0.35)


def sz(f):
    return os.path.getsize(f) if os.path.exists(f) else 0


def seg(e0, l0):
    with open(ERR, "rb") as f:
        f.seek(e0); lines = [l.decode("latin1") for l in f.read().splitlines()]
    ev = []
    for l in lines:
        m = EV.search(l)
        if m:
            ev.append(re.sub(r"^\[[^\]]*\]\s*\{[^}]*\}\s*", "", l).strip()[:110])
    mz = []
    if os.path.exists(LOG):
        with open(LOG, "rb") as f:
            f.seek(l0); mz = [l.decode("latin1") for l in f.read().splitlines() if MZ.search(l.decode("latin1"))]
    return ev, mz


def show(name, e0, l0):
    ev, mz = seg(e0, l0)
    kb = [x for x in ev if "wl_keyboard" in x]
    P("   wayland[%s]: keyboard enter/leave=%d  popup_done=%d get_popup=%d  touch down/up=%d  ptr events=%d" % (
        name, len(kb), sum("popup_done" in x for x in ev), sum("get_popup" in x for x in ev),
        sum("wl_touch" in x for x in ev), sum("wl_pointer" in x for x in ev)))
    for x in kb:
        P("     " + x)
    P("   moz focus/rollup/redirect lines=%d" % len(mz))
    for x in mz[:6]:
        P("     " + re.sub(r"^\[[^\]]*\]: ", "", x)[:140])


def ch(js):
    return run(js, "chrome")


def cen(expr):
    return ch("const b=%s;const r=b.getBoundingClientRect();return [Math.round((window.mozInnerScreenX+r.x+r.width/2)*window.devicePixelRatio),Math.round((window.mozInnerScreenY+r.y+r.height/2)*window.devicePixelRatio)]" % expr)


def ccen(id):
    c = run("const r=document.getElementById(%r).getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]" % id)
    b = ch("const r=gBrowser.selectedBrowser.getBoundingClientRect();return [(window.mozInnerScreenX+r.x)*window.devicePixelRatio,(window.mozInnerScreenY+r.y)*window.devicePixelRatio,window.devicePixelRatio]")
    return [b[0] + c[0] * b[2], b[1] + c[1] * b[2]]


def setpref(n, v):
    ch("Services.prefs.setBoolPref(%r,%s);return 1" % (n, "true" if v else "false"))


def state():
    return ch("const f=Services.focus;return {active:f.activeWindow===window, hasFocus:document.hasFocus(), el:f.focusedElement&&(f.focusedElement.id||f.focusedElement.localName), urlbarFocused:gURLBar.focused, view:gURLBar.view.isOpen, tabs:gBrowser.tabs.length, openPopups:[...document.querySelectorAll('panel,menupopup')].filter(p=>p.state!='closed').map(p=>p.id||p.localName)}")


def guard():
    ok = front()
    if not ok:
        P("   !! our window is not active (another app in front): scenario result unreliable")
    return ok


def reset():
    ch("gBrowser.selectedTab=gBrowser.tabs[0]; for(const p of [...document.querySelectorAll('panel,menupopup')].filter(p=>p.state!='closed')) p.hidePopup(); for(const t of [...gBrowser.tabs].slice(1)) gBrowser.removeTab(t); gURLBar.value=''; gURLBar.blur(); return 1")
    time.sleep(1)
    call("Marionette:SetContext", {"value": "content"}); call("WebDriver:Navigate", {"url": PAGE}); time.sleep(1.5)
    ch("gBrowser.selectedBrowser.focus(); return 1"); time.sleep(1)


def sc_a():
    reset(); g = guard(); e0, l0 = sz(ERR), sz(LOG)
    ptmp = cen("document.getElementById('PanelUI-menu-button')")
    tap(*ptmp); time.sleep(2)
    st1 = ch("return document.getElementById('appMenu-popup').state")
    pos = cen("document.getElementById('appMenu-new-tab-button2')||document.getElementById('appMenu-new-tab-button')")
    t0 = state()["tabs"]; tap(*pos); time.sleep(2); s = state()
    P("(a) app menu: open by tap -> %s; tap New Tab at %s: tabs %d->%d, menu now %s, state %s" % (st1, pos, t0, s["tabs"], s["openPopups"], s))
    show("a", e0, l0); return g and st1 == "open" and s["tabs"] == t0 + 1


def sc_b():
    reset(); g = guard(); e0, l0 = sz(ERR), sz(LOG)
    p = ccen("l"); tap(*p, hold=900); time.sleep(2)
    st1 = ch("return document.getElementById('contentAreaContextMenu').state")
    pos = cen("document.getElementById('context-openlinkintab')")
    t0 = state()["tabs"]; tap(*pos); time.sleep(2); s = state()
    P("(b) context menu: long-press link at %s -> %s; tap 'open link in new tab' at %s: tabs %d->%d, state %s" % (p, st1, pos, t0, s["tabs"], s))
    show("b", e0, l0); return g and st1 == "open" and s["tabs"] == t0 + 1


def sc_c():
    reset(); g = guard(); e0, l0 = sz(ERR), sz(LOG)
    p = ccen("s"); tap(*p); time.sleep(2)
    s1 = state()
    pos = cen("document.querySelector('#ContentSelectDropdown menupopup').children[2]")
    tap(*pos); time.sleep(2); val = run("return document.getElementById('s').value"); s = state()
    P("(c) select: tap at %s -> popups %s; tap 3rd option at %s: select.value=%r popups=%s focus=%s" % (p, s1["openPopups"], pos, val, s["openPopups"], s["el"]))
    show("c", e0, l0); return g and val == "three"


def sc_d():
    reset()
    call("Marionette:SetContext", {"value": "chrome"})
    try:
        call("WebDriver:SetTimeouts", {"script": 20000})
        call("WebDriver:ExecuteAsyncScript", {"script": "const done=arguments[arguments.length-1]; (async()=>{for (const u of ['firefox-one','firefox-two','fireplace']) await PlacesUtils.history.insert({url:'https://example.com/'+u, title:u, visits:[{date:new Date()}]}); done(1)})().catch(e=>done(String(e)))", "args": []})
    except SystemExit as e:
        P("   (history insert failed: %s)" % str(e)[:80])
    time.sleep(1); g = guard(); e0, l0 = sz(ERR), sz(LOG)
    pos = cen("document.getElementById('urlbar-input')"); tap(*pos); time.sleep(2.5)
    s0 = state(); P("(d) urlbar tap at %s -> focused=%s activeWindow=%s hasFocus=%s" % (pos, s0["urlbarFocused"], s0["active"], s0["hasFocus"]))
    typ("fir"); time.sleep(2); s1 = state(); v1 = ch("return gURLBar.value")
    P("    typed 'fir': value=%r view.isOpen=%s urlbar focused=%s popups=%s active=%s" % (v1, s1["view"], s1["urlbarFocused"], s1["openPopups"], s1["active"]))
    ch("gURLBar.search('fir'); return 1"); time.sleep(2.5); s1 = state()
    P("    gURLBar.search('fir') (OSK commits do not open the view by themselves): view.isOpen=%s focused=%s popups=%s" % (s1["view"], s1["urlbarFocused"], s1["openPopups"]))
    typ("e"); time.sleep(1.5); v2 = ch("return gURLBar.value"); s2 = state()
    P("    typed 'e' with suggestion popup open: value=%r view.isOpen=%s focused=%s" % (v2, s2["view"], s2["urlbarFocused"]))
    # tap on a suggestion row (real touch on the popup), keyboard focus must stay/return sensibly
    row = cen("document.querySelector('.urlbarView-row')") if s2["view"] else None
    if row:
        tap(*row); time.sleep(2.5); s3 = state(); P("    tapped first suggestion row at %s: state %s" % (row, s3))
    show("d", e0, l0); return g and v1.lower() == "fir" and v2.lower() == "fire" and s1["view"]


def sc_e():
    reset(); g = guard(); e0, l0 = sz(ERR), sz(LOG)
    # open + dismiss app menu by tapping outside (on the page), then type into a page field via the OSK
    tap(*cen("document.getElementById('PanelUI-menu-button')")); time.sleep(2)
    o1 = ch("return document.getElementById('appMenu-popup').state")
    tap(*cen("document.getElementById('PanelUI-menu-button')")); time.sleep(1.5)
    o2 = ch("return document.getElementById('appMenu-popup').state")
    ptap(*[v for v in (ccen("i")[0], ccen("i")[1] + 67)]); time.sleep(2.5)
    typ("ab"); time.sleep(1); val = run("return document.getElementById('i').value"); s = state()
    P("(e) app menu %s; tap outside -> %s; then tap page input + OSK 'ab': input.value=%r focus=%s active=%s" % (o1, o2, val, s["el"], s["active"]))
    # same after context menu dismissed with Escape-equivalent tap outside
    p = ccen("l"); tap(*p, hold=900); time.sleep(2); c1 = ch("return document.getElementById('contentAreaContextMenu').state")
    ptap(500, 1750); time.sleep(1.5); c2 = ch("return document.getElementById('contentAreaContextMenu').state")
    ptap(ccen("i")[0], ccen("i")[1] + 67); time.sleep(2.5); typ("cd"); time.sleep(1)
    val2 = run("return document.getElementById('i').value")
    P("    context menu %s; tap outside -> %s; then input + OSK 'cd': input.value=%r (expect abcd, case-insensitive)" % (c1, c2, val2))
    show("e", e0, l0); return g and val.lower() == "ab" and val2.lower() == "abcd"


P.lost = False
CFGS = ((False, False), (True, False), (False, True), (True, True))
for redirect, keep in [CFGS[int(sys.argv[3])]] if len(sys.argv) > 3 else CFGS:
    setpref("widget.wayland.redirect-touch-to-popup", redirect); setpref("widget.wayland.keep-popups-on-focus-transfer", keep)
    P("=== redirect-touch-to-popup=%s keep-popups-on-focus-transfer=%s" % (redirect, keep))
    for n in ONLY:
        for attempt in (1, 2):
            try:
                ok = globals()["sc_" + n]()
            except (SystemExit, Lost) as e:
                P("   scenario interrupted:", str(e)[:150]); ok = False; P.lost = isinstance(e, Lost)
            else:
                P.lost = False
            P("   -> %s ok=%s (attempt %d)" % (n, ok, attempt))
            if ok or attempt == 2 or not P.lost:
                break
open("%s/results-%s.txt" % (W, TAG), "a").write("\n".join(out) + "\n")
