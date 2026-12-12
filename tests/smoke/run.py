#!/usr/bin/env python3
"""Smoke tests for the phone layout, driven over Marionette in a headless dev copy on the phone.

  flock /tmp/phone.lock tests/smoke/run.py            run against the dev copy in ~/ffsfos (see deploy.sh)
  tests/smoke/run.py --no-launch [--port 2828]        use an already running Firefox with Marionette

Two sessions are started with fresh profiles: the default phone layout, then
browser.window.phone-layout=false. Exits non-zero if any check fails.
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
DEV_RUN = os.path.join(HERE, "..", "..", "tools-ft", "dev-run.sh")


class Marionette:
    def __init__(self, port, timeout=90):
        end = time.time() + timeout
        while True:
            try:
                self.sock = socket.create_connection(("127.0.0.1", port), timeout=10)
                self.f = self.sock.makefile("rb")
                self._read()
                break
            except (OSError, ValueError, EOFError):
                if time.time() > end:
                    raise SystemExit("Marionette did not come up on port %d" % port)
                time.sleep(2)
        self.sock.settimeout(120)
        self.n = 0
        self.call("WebDriver:NewSession", {"capabilities": {}})
        self.call("Marionette:SetContext", {"value": "chrome"})

    def _read(self):
        head = b""
        while not head.endswith(b":"):
            c = self.f.read(1)
            if not c:
                raise EOFError
            head += c
        return json.loads(self.f.read(int(head[:-1])))

    def call(self, cmd, params=None):
        self.n += 1
        msg = json.dumps([0, self.n, cmd, params or {}]).encode()
        self.sock.sendall(str(len(msg)).encode() + b":" + msg)
        r = self._read()
        if r[2]:
            raise RuntimeError(r[2].get("message", r[2]) if isinstance(r[2], dict) else r[2])
        return r[3]

    def js(self, script):
        return self.call("WebDriver:ExecuteScript", {"script": script, "args": []})["value"]


GEOM = """
const sleep = ms => new Promise(r => setTimeout(r, ms));
const rect = e => {
  let r = e.getOuterScreenRect ? e.getOuterScreenRect() : e.getBoundingClientRect();
  if (!e.getOuterScreenRect) r = {x: r.x + window.mozInnerScreenX, y: r.y + window.mozInnerScreenY, width: r.width, height: r.height};
  return {l: r.x, t: r.y, r: r.x + r.width, b: r.y + r.height, w: r.width, h: r.height};
};
"""

# Opens a panel, waits for it to be open and returns its geometry relative to the window and toolbox.
PANEL = GEOM + """
const panel = () => (GETPANEL);
await (OPEN);
for (let i = 0; i < 40 && panel().state != "open"; i++) await sleep(250);
await sleep(1000);
let p = panel(), out = {state: p.state, id: p.id};
if (p.state == "open") {
  out.panel = rect(p);
  out.win = rect(document.documentElement);
  out.toolbox = rect(document.getElementById("navigator-toolbox"));
  p.hidePopup();
  for (let i = 0; i < 20 && p.state != "closed"; i++) await sleep(250);
}
return out;
"""

TRAY = """return (async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  document.getElementById("alltabs-button").click();
  const p = document.getElementById("allTabsMenu-allTabsView").closest("panel");
  for (let i = 0; i < 40 && p.state != "open"; i++) await sleep(250);
  await sleep(1000);
  let n = document.querySelectorAll("#allTabsMenu-allTabsView .all-tabs-item").length;
  p.hidePopup();
  for (let i = 0; i < 20 && p.state != "closed"; i++) await sleep(250);
  return {state: p.state, items: n, tabs: gBrowser.tabs.length};
})()"""


def check_panel(m, name, open_js, panel_js, results, phone=True):
    script = "return (async () => {%s})();" % PANEL.replace("GETPANEL", panel_js).replace("OPEN", open_js)
    try:
        g = m.js(script)
    except Exception as e:
        results.append((name + " opens", False, str(e)[:100]))
        return
    if g["state"] != "open":
        results.append((name + " opens", False, "state=" + g["state"]))
        return
    p, w, t = g["panel"], g["win"], g["toolbox"]
    tol = 2
    inside = p["l"] >= w["l"] - tol and p["r"] <= w["r"] + tol and p["t"] >= w["t"] - tol and p["b"] <= w["b"] + tol
    results.append((name + " opens", True, g["id"]))
    results.append((name + " inside window", inside, "panel x %d..%d y %d..%d, window x %d..%d y %d..%d" % (
        p["l"], p["r"], p["t"], p["b"], w["l"], w["r"], w["t"], w["b"])))
    if not phone:
        return
    results.append((name + " above toolbox", p["b"] <= t["t"] + tol, "panel bottom %d, toolbox top %d" % (p["b"], t["t"])))
    ratio = p["w"] / w["w"]
    results.append((name + " width ~ window", 0.9 <= ratio <= 1.01, "%.2f of window width" % ratio))


# Headless Marionette cannot synthesize a trusted long-press: the sheet is opened
# through PhoneLayout directly, the real gesture is covered on the device.
CONTEXT_STYLE = GEOM + """return (async () => {
  const menu = document.getElementById("contentAreaContextMenu");
  const phone = Services.prefs.getBoolPref("browser.window.phone-layout", false);
  const {PhoneLayout} = ChromeUtils.importESModule("moz-src:///browser/components/customizableui/PhoneLayout.sys.mjs");
  menu.addEventListener("popupshowing", e => { for (let el of menu.querySelectorAll("menuitem,menuseparator,menu")) el.hidden = false; }, {once: true, capture: false});
  PhoneLayout.openContextMenu(menu, new PointerEvent("contextmenu", {screenX: 20, screenY: 20}));
  for (let i = 0; i < 40 && menu.state != "open"; i++) await sleep(250);
  await sleep(500);
  let cs = id => getComputedStyle(document.getElementById(id));
  let out = {state: menu.state, openlink: cs("context-openlink").display, private: cs("context-openlinkprivate").display};
  if (menu.state == "open") {
    out.rowHeight = document.getElementById("context-copylink").getBoundingClientRect().height;
    out.menu = rect(menu); out.win = rect(document.documentElement);
    out.toolbox = rect(document.getElementById("navigator-toolbox"));
    menu.hidePopup();
    for (let i = 0; i < 20 && menu.state != "closed"; i++) await sleep(250);
  }
  return out;
})()"""


# Which items each target keeps after PhoneLayout prunes the menu (the menu object is faked, so no long-press is needed).
PRUNE_STYLE = """
  const menu = document.getElementById("contentAreaContextMenu");
  const {PhoneLayout} = ChromeUtils.importESModule("moz-src:///browser/components/customizableui/PhoneLayout.sys.mjs");
  const shown = id => getComputedStyle(document.getElementById(id)).display != "none";
  const ids = ["context-openlinkintab", "context-copylink", "context-bookmarklink", "context-saveimage", "context-copyimage",
               "context-viewsource", "context-inspect", "context-savepage", "context-print-selection", "context-selectall",
               "context-copy", "context-paste", "context-searchselect", "context-back", "context-reload", "context-openlink"];
  const out = {};
  const targets = {
    link: {onLink: true}, image: {onImage: true}, selection: {isTextSelected: true},
    editable: {onTextInput: true, onEditable: true}, page: {},
  };
  for (let [name, t] of Object.entries(targets)) {
    PhoneLayout.pruneContextMenu(menu, t, true);
    out[name] = ids.filter(shown);
  }
  PhoneLayout.pruneContextMenu(menu, {}, false);
  out.off = ids.filter(id => document.getElementById(id).hasAttribute("data-phone-pruned"));
  return out;
"""

PRUNE_EXPECTED = {
    "link": ["context-openlinkintab", "context-copylink", "context-bookmarklink"],
    "image": ["context-saveimage", "context-copyimage"],
    "selection": ["context-selectall", "context-copy", "context-searchselect"],
    "editable": ["context-selectall", "context-copy", "context-paste"],
    "page": ["context-selectall", "context-back", "context-reload"],
    "off": [],
}


def prune_checks(m, results):
    try:
        g = m.js(PRUNE_STYLE)
    except Exception as e:
        results.append(("context menu pruning", False, str(e)[:100]))
        return
    for name, want in PRUNE_EXPECTED.items():
        results.append(("context menu pruned for " + name, sorted(g[name]) == sorted(want), "kept %s" % g[name]))


def context_checks(m, results, phone):
    pre = "" if phone else "desktop: "
    try:
        g = m.js(CONTEXT_STYLE)
    except Exception as e:
        results.append((pre + "context menu opens", False, str(e)[:100]))
        return
    results.append((pre + "context menu opens", g["state"] == "open", g["state"]))
    if g["state"] != "open":
        return
    results.append((pre + "context menu window items", (g["openlink"] == "none" and g["private"] == "none") == phone,
                    "new window display=%s, private=%s" % (g["openlink"], g["private"])))
    if phone:
        prune_checks(m, results)
        mm, w, t = g["menu"], g["win"], g["toolbox"]
        results.append(("context sheet above toolbox", mm["b"] <= t["t"] + 2, "sheet bottom %d, toolbox top %d" % (mm["b"], t["t"])))
        results.append(("context sheet inside window", mm["l"] >= w["l"] - 2 and mm["r"] <= w["r"] + 2 and mm["t"] >= w["t"] - 2,
                        "sheet x %d..%d, window x %d..%d" % (mm["l"], mm["r"], w["l"], w["r"])))
        results.append(("context sheet rows are 48px", abs(g["rowHeight"] - 48) < 1, "row %.1f" % g["rowHeight"]))


def phone_checks(m, results):
    window_checks(m, results)
    m.js("for (let w of [...Services.wm.getEnumerator('navigator:browser')]) if (w != window) w.close(); return 1;")
    results.append(("phone layout pref on", m.js("return Services.prefs.getBoolPref('browser.window.phone-layout', false)") is True, ""))
    cover = m.js("""
        let {PhoneCover} = ChromeUtils.importESModule("moz-src:///browser/components/customizableui/PhoneCover.sys.mjs");
        let on = PhoneCover.isEnabled();
        Services.prefs.setBoolPref("browser.window.phone-layout.cover", false);
        let off = PhoneCover.isEnabled();
        Services.prefs.clearUserPref("browser.window.phone-layout.cover");
        return {on, off, service: "@mozilla.org/widget/sailfishcover;1" in Cc};
    """)
    results.append(("app cover on by default, off with its pref, service registered",
                    cover["on"] is True and cover["off"] is False and cover["service"], str(cover)))
    lay = m.js(GEOM + """
        let w = rect(document.documentElement), n = rect(document.getElementById("nav-bar"));
        return {navMid: (n.t + n.b) / 2 - w.t, winH: w.h};""")
    results.append(("bottom toolbar present", lay["navMid"] > lay["winH"] / 2,
                    "nav-bar mid %d of %d" % (lay["navMid"], lay["winH"])))
    m.js("""for (let i = 0; i < 2; i++) gBrowser.addTab("about:blank", {triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal()});
            return new Promise(r => setTimeout(r, 1500));""")
    try:
        tray = m.js(TRAY)
        results.append(("tab tray opens and lists tabs", tray["items"] >= tray["tabs"] >= 3,
                        "%d items for %d tabs" % (tray["items"], tray["tabs"])))
    except Exception as e:
        results.append(("tab tray opens and lists tabs", False, str(e)[:100]))
    panels = [
        ("appMenu", "PanelUI.show()", "document.getElementById('appMenu-popup')"),
        ("all-tabs", "document.getElementById('alltabs-button').click()",
         "document.getElementById('allTabsMenu-allTabsView').closest('panel')"),
        ("extensions", "gUnifiedExtensions.togglePanel()", "document.getElementById('unified-extensions-panel')"),
        ("page-action", "BrowserPageActions.showPanel()", "document.getElementById('pageActionPanel')"),
    ]
    for name, open_js, panel_js in panels:
        check_panel(m, name, open_js, panel_js, results)
    context_checks(m, results, True)
    autohide_checks(m, results)


AUTOHIDE = GEOM + """return (async () => {
  const {PhoneAutohide} = ChromeUtils.importESModule("moz-src:///browser/components/customizableui/PhoneAutohide.sys.mjs");
  const root = document.documentElement, toolbox = document.getElementById("navigator-toolbox");
  const st = () => root.getAttribute("phone-autohide");
  const content = () => rect(gBrowser.selectedBrowser).h;
  const scroll = d => { PhoneAutohide.onScroll(window, gBrowser.selectedBrowser, d); return sleep(400); };
  const out = {};
  Services.prefs.setStringPref("browser.window.phone-layout.autohide", "never");
  await sleep(200);
  out.neverHandle = !!document.getElementById("phone-autohide-handle");
  await scroll("down");
  out.neverState = st();
  Services.prefs.setStringPref("browser.window.phone-layout.autohide", "always");
  await sleep(200);
  out.shown = {h: content(), top: rect(toolbox).t};
  await scroll("down");
  out.hidden = {state: st(), h: content(), top: rect(toolbox).t, handle: getComputedStyle(document.getElementById("phone-autohide-handle")).display};
  await scroll("up");
  out.peek = {state: st(), h: content(), top: rect(toolbox).t};
  await scroll("down");
  document.getElementById("phone-autohide-handle").click();
  await sleep(400);
  out.handleClick = st();
  await scroll("down");
  gURLBar.focus();
  await sleep(400);
  out.focus = st();
  await scroll("down");
  out.focusBlocksHide = st();
  gURLBar.blur();
  await scroll("down");
  out.hiddenAgain = st();
  await scroll("top");
  out.top = st();
  await scroll("down");
  gBrowser.selectedTab = gBrowser.addTab("about:blank", {triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal()});
  await sleep(600);
  out.tabSwitch = st();
  gBrowser.removeCurrentTab();
  Services.prefs.setStringPref("browser.window.phone-layout.autohide", "never");
  await sleep(300);
  out.neverClears = [st(), !!document.getElementById("phone-autohide-handle")];
  return out;
})()"""


def autohide_checks(m, results):
    try:
        g = m.js(AUTOHIDE)
    except Exception as e:
        results.append(("autohide runs", False, str(e)[:100]))
        return
    tol = 2
    results.append(("autohide never: no handle, no hiding", not g["neverHandle"] and g["neverState"] is None, "%s" % g["neverState"]))
    results.append(("autohide hides the toolbox", g["hidden"]["state"] == "hidden", g["hidden"]["state"]))
    results.append(("autohide hidden toolbox is below the window", g["hidden"]["top"] >= g["shown"]["top"] + 40, "top %d, was %d" % (g["hidden"]["top"], g["shown"]["top"])))
    results.append(("autohide gives the space to the content", g["hidden"]["h"] > g["shown"]["h"] + 40, "content %d -> %d" % (g["shown"]["h"], g["hidden"]["h"])))
    results.append(("autohide reveal handle shown when hidden", g["hidden"]["handle"] != "none", g["hidden"]["handle"]))
    results.append(("autohide scroll up peeks over the content", g["peek"]["state"] == "peek" and abs(g["peek"]["h"] - g["hidden"]["h"]) <= tol
                    and abs(g["peek"]["top"] - g["shown"]["top"]) <= tol, "%s, content %d" % (g["peek"]["state"], g["peek"]["h"])))
    results.append(("autohide handle click peeks", g["handleClick"] == "peek", str(g["handleClick"])))
    results.append(("autohide urlbar focus shows the toolbox", g["focus"] is None, str(g["focus"])))
    results.append(("autohide urlbar focus blocks hiding", g["focusBlocksHide"] is None, str(g["focusBlocksHide"])))
    results.append(("autohide hides again after blur", g["hiddenAgain"] == "hidden", str(g["hiddenAgain"])))
    results.append(("autohide top of page shows the toolbox", g["top"] is None, str(g["top"])))
    results.append(("autohide tab switch shows the toolbox", g["tabSwitch"] is None, str(g["tabSwitch"])))
    results.append(("autohide switched off restores the toolbox", g["neverClears"] == [None, False], str(g["neverClears"])))


WINDOWS = """let n = 0, t = 0;
  for (let w of Services.wm.getEnumerator("navigator:browser")) { n++; t += w.gBrowser.tabs.length; }
  return {windows: n, tabs: t};"""

# Each trigger runs in chrome and must leave exactly one window; "tabs" says whether a tab is expected.
WINDOW_TRIGGERS = [
    ("OpenBrowserWindow()", "OpenBrowserWindow(); return 1;", True),
    ("cmd_newNavigator", "document.getElementById('cmd_newNavigator').doCommand(); return 1;", True),
    ("openWebLinkIn window", "openWebLinkIn('about:blank', 'window'); return 1;", True),
    ("duplicateTabIn window", "duplicateTabIn(gBrowser.selectedTab, 'window'); return 1;", None),
    ("replaceTabWithWindow", "gBrowser.addTab('about:blank', {triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal()}); gBrowser.replaceTabWithWindow(gBrowser.tabs.at(-1)); return 1;", None),
    ("remote -new-window", "return remoteCommand(['-new-window', 'about:blank']);", True),
    ("remote -browser", "return remoteCommand(['-browser']);", False),
    ("remote no arguments (second launch)", "return remoteCommand([]);", False),
    ("remote URL", "return remoteCommand(['about:blank']);", True),
]

# nsCommandLine has no contract ID, so a remote command line is mocked for the real handlers.
REMOTE = """const remoteCommand = args => {
  args = [...args];
  let take = (flag, param) => {
    let i = args.indexOf("-" + flag);
    if (i == -1) return null;
    let v = param ? args[i + 1] : true;
    args.splice(i, param ? 2 : 1);
    return v;
  };
  let cl = {
    state: Ci.nsICommandLine.STATE_REMOTE_AUTO,
    preventDefault: false,
    get length() { return args.length; },
    getArgument: i => args[i],
    findFlag: f => args.indexOf("-" + f),
    handleFlag: f => !!take(f, false),
    handleFlagWithParam: f => take(f, true),
    removeArguments: (a, b) => args.splice(a, b - a + 1),
    resolveURI: s => Services.io.newURI(s),
    resolveFile: s => { throw Components.Exception("", Cr.NS_ERROR_FAILURE); },
    workingDirectory: null,
  };
  for (let c of ["@mozilla.org/browser/clh;1", "@mozilla.org/browser/final-clh;1"]) {
    Cc[c].getService(Ci.nsICommandLineHandler).handle(cl);
  }
  return 1;
};
"""

CONTENT_TRIGGERS = [
    ("window.open popup", "window.open('about:blank', '_blank', 'popup,width=300,height=300')"),
    ("window.open _blank", "window.open('about:blank', '_blank')"),
    ("window.open named", "window.open('about:blank', 'named', 'width=300,height=300,left=10,top=10')"),
    ("target=_blank link", "let a = document.createElement('a'); a.href = 'about:blank'; a.target = '_blank'; document.body.append(a); a.click()"),
    ("shift-click link", "let a = document.createElement('a'); a.href = 'about:blank'; document.body.append(a); a.dispatchEvent(new MouseEvent('click', {bubbles: true, cancelable: true, shiftKey: true}))"),
]


def window_checks(m, results):
    m.js("return new Promise(r => setTimeout(r, 2000))")
    for name, body, _ in WINDOW_TRIGGERS:
        try:
            m.js("for (let w of [...Services.wm.getEnumerator('navigator:browser')]) if (w != window) w.close(); return 1;")
            m.js(REMOTE + body)
            m.js("return new Promise(r => setTimeout(r, 2500))")
            w = m.js(WINDOWS)
            handles = len(m.call("WebDriver:GetWindowHandles"))
            results.append(("one window after " + name, w["windows"] == 1 and handles == 1,
                            "%d windows, %d handles, %d tabs" % (w["windows"], handles, w["tabs"])))
        except Exception as e:
            results.append(("one window after " + name, False, str(e)[:100]))
    m.js("gBrowser.selectedBrowser.loadURI(Services.io.newURI('https://example.org/'), {triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal()}); return new Promise(r => setTimeout(r, 4000))")
    for name, script in CONTENT_TRIGGERS:
        try:
            m.call("Marionette:SetContext", {"value": "content"})
            try:
                m.js(script + "; return 1;")
            finally:
                m.call("Marionette:SetContext", {"value": "chrome"})
            m.js("return new Promise(r => setTimeout(r, 2500))")
            w = m.js(WINDOWS)
            results.append(("one window after " + name, w["windows"] == 1, "%d windows, %d tabs" % (w["windows"], w["tabs"])))
        except Exception as e:
            results.append(("one window after " + name, False, str(e)[:100]))
    m.js("OpenBrowserWindow({private: true}); return new Promise(r => setTimeout(() => r(1), 2500))")
    w = m.js(WINDOWS)
    results.append(("private window stays possible", w["windows"] == 2, "%d windows" % w["windows"]))


def desktop_window_checks(m, results):
    m.js("return new Promise(r => setTimeout(r, 2000))")
    m.js("OpenBrowserWindow(); return new Promise(r => setTimeout(() => r(1), 3000))")
    w = m.js(WINDOWS)
    results.append(("desktop: New Window still opens a window", w["windows"] == 2, "%d windows" % w["windows"]))


def desktop_checks(m, results):
    desktop_window_checks(m, results)
    results.append(("phone layout pref off", m.js("return Services.prefs.getBoolPref('browser.window.phone-layout', true)") is False, ""))
    lay = m.js(GEOM + """
        let w = rect(document.documentElement), n = rect(document.getElementById("nav-bar")),
            b = rect(gBrowser.selectedBrowser);
        let vis = id => { let e = document.getElementById(id); return !!e && !e.hidden && getComputedStyle(e).display != "none"; };
        return {navMid: (n.t + n.b) / 2 - w.t, winH: w.h, navAboveContent: n.b <= b.t + 2,
                tabs: vis("TabsToolbar"), ext: vis("unified-extensions-button"), sidebar: vis("sidebar-button"),
                alltabs: vis("alltabs-button")};""")
    results.append(("desktop: nav-bar on top", lay["navAboveContent"] and lay["navMid"] < lay["winH"] / 2,
                    "nav-bar mid %d of %d" % (lay["navMid"], lay["winH"])))
    results.append(("desktop: tab strip visible", lay["tabs"], ""))
    results.append(("desktop: extensions button visible", lay["ext"], ""))
    results.append(("desktop: sidebar button visible", lay["sidebar"], ""))
    results.append(("desktop: all-tabs button visible", lay["alltabs"], ""))
    context_checks(m, results, False)
    check_panel(m, "desktop appMenu", "PanelUI.show()", "document.getElementById('appMenu-popup')", results, phone=False)


class Device:
    def __init__(self, host, rdir, port):
        self.host, self.rdir, self.port = host, rdir, port
        self.pid = None
        self.fwd = None

    def ssh(self, cmd):
        return subprocess.run(["ssh", "-o", "ConnectTimeout=15", self.host, cmd], check=True, stdout=subprocess.PIPE,
                              text=True).stdout.strip()

    def start(self, userjs):
        subprocess.run(["scp", "-q", DEV_RUN, "%s:%s/dev-run.sh" % (self.host, self.rdir)], check=True)
        prof = "$HOME/%s-smoke/profile" % self.rdir
        self.pid = self.ssh(
            "chmod +x ~/%(d)s/dev-run.sh; rm -rf %(p)s; mkdir -p %(p)s; printf '%%s' '%(u)s' > %(p)s/user.js; cd ~/%(d)s; "
            "SFOS_HEADLESS=1 SFOS_PROFILE=%(p)s nohup ./dev-run.sh --marionette > ~/%(d)s-smoke/out.log 2>&1 </dev/null & echo $!"
            % {"d": self.rdir, "p": prof, "u": userjs})
        self.fwd = subprocess.Popen(["ssh", "-N", "-L", "%d:127.0.0.1:2828" % self.port, self.host])

    def stop(self):
        if self.fwd:
            self.fwd.terminate()
            self.fwd.wait()
            self.fwd = None
        if self.pid:
            self.ssh("kill %s 2>/dev/null; sleep 3; kill -0 %s 2>/dev/null && kill -9 %s; true" % ((self.pid,) * 3))
            self.pid = None


def run_session(args, userjs, checks):
    results = []
    dev = None
    if not args.no_launch:
        dev = Device(args.host, args.remote_dir, args.port)
        dev.start(userjs)
    try:
        m = Marionette(args.port)
        m.js("return new Promise(r => setTimeout(r, 3000))")
        checks(m, results)
    except BaseException as e:
        results.append(("session", False, "%s: %s" % (type(e).__name__, str(e)[:100])))
    finally:
        if dev:
            dev.stop()
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-launch", action="store_true", help="use a Firefox already listening on --port")
    ap.add_argument("--host", default="sailfish.usb")
    ap.add_argument("--remote-dir", default="ffsfos", help="dev copy directory under the phone's $HOME")
    ap.add_argument("--port", type=int, default=2828)
    ap.add_argument("--only", choices=["phone", "desktop"])
    args = ap.parse_args()
    results = []
    if args.only != "desktop":
        results += run_session(args, 'user_pref("dom.disable_open_during_load", false);', phone_checks)
    if args.only != "phone":
        results += run_session(args, 'user_pref("browser.window.phone-layout", false);', desktop_checks)
    w = max(len(r[0]) for r in results)
    for name, ok, info in results:
        print("%-*s  %s  %s" % (w, name, "PASS" if ok else "FAIL", info))
    failed = [r for r in results if not r[1]]
    print("\n%d checks, %d failed" % (len(results), len(failed)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
