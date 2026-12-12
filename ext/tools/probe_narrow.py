#!/usr/bin/env python3
"""Run ON THE PHONE: headless 361x795 CSS px dev-copy Firefox, measure narrow about pages with the
<=480px CSS present vs removed. Usage: python3 probe_narrow.py OUTDIR [url ...]
Own profile/port, so it does not touch the user's Firefox. Screenshots as PNG in OUTDIR."""
import base64, json, os, socket, subprocess, sys, time

OUT = sys.argv[1]
URLS = sys.argv[2:] or ["about:preferences", "about:addons", "about:logins", "about:home"]
HOME = os.path.expanduser("~")
D = HOME + "/ffsfos/firefox"
PROF = HOME + "/ffsfos-ext0917/profile"
PORT = 2849
os.makedirs(OUT, exist_ok=True)
os.makedirs(PROF, exist_ok=True)
open(PROF + "/user.js", "w").write(
    'user_pref("marionette.port", %d);\n'
    'user_pref("dom.meta-viewport.enabled", false);\n'
    'user_pref("layout.css.devPixelsPerPx", "1");\n'
    'user_pref("browser.shell.checkDefaultBrowser", false);\n'
    'user_pref("datareporting.policy.dataSubmissionEnabled", false);\n'
    'user_pref("browser.startup.homepage_override.mstone", "ignore");\n'
    'user_pref("browser.aboutwelcome.enabled", false);\n'
    'user_pref("marionette.prefs.recommended", false);\n'
    'user_pref("browser.newtabpage.activity-stream.testing.shouldInitializeFeeds", true);\n' % PORT)
env = dict(os.environ,
           LD_LIBRARY_PATH=D + "/sfoslib:" + D, XDG_RUNTIME_DIR="/run/user/100000",
           WAYLAND_DISPLAY="/run/display/wayland-0", GDK_BACKEND="wayland", MOZ_ENABLE_WAYLAND="1",
           GTK_PATH=D + "/sfoslib/gtk-3.0", GDK_PIXBUF_MODULE_FILE="/dev/null",
           DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/100000/dbus/user_bus_socket",
           MOZ_HEADLESS="1", MOZ_HEADLESS_WIDTH="361", MOZ_HEADLESS_HEIGHT="795",
           MOZ_DISABLE_CONTENT_SANDBOX="1", MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1")
log = open(OUT + "/firefox.log", "w")
p = subprocess.Popen([D + "/firefox", "--no-remote", "--profile", PROF, "--marionette", "-purgecaches", "about:blank"],
                     env=env, stdout=log, stderr=log, cwd=D)
open(OUT + "/pid", "w").write(str(p.pid))


def conn():
    for _ in range(90):
        try:
            s = socket.create_connection(("127.0.0.1", PORT))
            break
        except OSError:
            time.sleep(1)
    else:
        raise SystemExit("no marionette")
    f = s.makefile("rwb", buffering=0)

    def rd():
        n = b""
        while not n.endswith(b":"):
            n += f.read(1)
        k = int(n[:-1])
        b = b""
        while len(b) < k:
            b += f.read(k - len(b))
        return json.loads(b)
    rd()
    i = [0]

    def call(cmd, params=None):
        i[0] += 1
        m = json.dumps([0, i[0], cmd, params or {}]).encode()
        f.write(str(len(m)).encode() + b":" + m)
        r = rd()
        if r[2]:
            return {"error": r[2]}
        return r[3]
    return call


MEASURE = r"""
const out = {sheets: [...document.styleSheets].map(s => (s.href || "inline").split("/").pop()), iw: innerWidth, sw: document.documentElement.scrollWidth, over: []};
const walk = (root, depth) => {
  for (const el of root.querySelectorAll("*")) {
    const r = el.getBoundingClientRect();
    if (r.width && (r.right > innerWidth + 1 || r.left < -1) && out.over.length < 12) {
      out.over.push((el.localName + (el.id ? "#" + el.id : "") + "." + String(el.className).slice(0, 30)) + " L" + Math.round(r.left) + " R" + Math.round(r.right));
    }
    if (el.shadowRoot && depth < 8) walk(el.shadowRoot, depth + 1);
  }
};
walk(document, 0);
{ const mc = document.querySelector(".main-content"); if (mc) { const cs = getComputedStyle(mc); out.mainPadding = [cs.paddingLeft, cs.paddingRight]; out.mainContentBox = Math.round(mc.getBoundingClientRect().width - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)); }
  const cat = document.querySelector("#categories"); if (cat) out.catMargin = getComputedStyle(cat).getPropertyValue("--page-nav-margin-inline-start"); }
out.body = document.body ? document.body.innerText.length + ":" + document.body.children.length + ":" + (document.querySelector("#root") ? document.querySelector("#root").innerHTML.length : -1) : -1;
for (const q of [".nova-enabled", "#main", ".main-content", "#categories", "moz-page-nav", "#sidebar", "login-list", "login-item", "#text-layout-controls", "#color-controls"]) {
  const e = document.querySelector(q);
  if (e) { const r = e.getBoundingClientRect(); out[q] = [Math.round(r.left), Math.round(r.width)]; }
}
return out;
"""

STRIP = r"""
// Remove the max-width:480px rules (and *phone* sheets) of the files under test from document and shadow roots.
if (location.href.startsWith("about:logins")) {
  // aboutLogins stylesheets are cross-origin to script: restore the pre-patch values with an override sheet.
  const mk = (css) => { const sh = new CSSStyleSheet(); sh.replaceSync(css); return sh; };
  document.adoptedStyleSheets = [mk("body{--sidebar-width:270px!important;grid-template-columns:var(--sidebar-width) 1fr!important;grid-template-rows:auto 1fr!important} header{padding-inline-start:16px!important;padding-inline-end:23px!important} login-filter{min-width:200px!important;margin-inline:40px auto!important;flex-grow:0.5!important} login-list{grid-row:1/4!important}")];
  const li = document.querySelector("login-item");
  if (li && li.shadowRoot) li.shadowRoot.adoptedStyleSheets = [mk(".container{padding-inline:20px!important} .header{flex-wrap:nowrap!important;gap:0!important;margin-block:5px 40px!important}")];
  return [1, ["logins override sheets"]];
}
if (/^about:(home|newtab)/.test(location.href)) {
  // The bundle is cross-origin to script: re-inject its source without the narrow nova grid rules.
  const sh = [...document.styleSheets].find(x => /activity-stream\.css$/.test(x.href || ""));
  let t = arguments[0]; const dropped = [];
  for (let i = t.indexOf("@media"); i >= 0; i = t.indexOf("@media", i + 1)) {
    const b = t.indexOf("{", i); let d = 0, j = b;
    for (; j < t.length; j++) { if (t[j] == "{") d++; else if (t[j] == "}" && --d == 0) break; }
    const blk = t.slice(i, j + 1);
    if (/510px/.test(blk.slice(0, b - i)) && /nova-enabled/.test(blk) && /display:\s*flex|repeat\(4/.test(blk)) { dropped.push(blk.length + ":" + blk.slice(0, 160)); t = t.slice(0, i) + t.slice(j + 1); i--; }
  }
  sh.disabled = true;
  const st = document.createElement("style"); st.textContent = t; document.head.appendChild(st);
  return [dropped.length, dropped, sh.href];
}
const FILES = /preferences\.css|aboutaddons|aboutLogins|login-item|aboutReader|phone|activity-stream/;
let n = 0; const names = [];
const strip = (sheet) => {
  let rules; try { rules = sheet.cssRules; } catch (e) { return; }
  if (sheet.href && FILES.test(sheet.href) && /phone/.test(sheet.href)) { sheet.disabled = true; n++; return; }
  if (!(sheet.href && FILES.test(sheet.href))) return;
  const rm = (list) => {
    for (let i = list.cssRules.length - 1; i >= 0; i--) {
      const r = list.cssRules[i];
      if (r.media && (/max-width:\s*480px/.test(r.media.mediaText) || (/510px/.test(r.media.mediaText) && /nova-enabled/.test(r.cssText) && /display: flex|repeat\(4/.test(r.cssText)))) { names.push((sheet.href||"").split("/").pop() + ":" + (list.selectorText || "top") + ">" + r.media.mediaText); list.deleteRule(i); n++; }
      else if (r.cssRules) rm(r);
    }
  };
  rm(sheet);
};
const all = (root, depth) => {
  for (const s of root.styleSheets) strip(s);
  for (const s of (root.adoptedStyleSheets || [])) strip(s);
  if (depth > 8) return;
  for (const el of root.querySelectorAll("*")) if (el.shadowRoot) all(el.shadowRoot, depth + 1);
};
all(document, 0);
document.documentElement.style.display = "none"; document.documentElement.offsetWidth; document.documentElement.style.display = ""; return [n, names];
"""

call = conn()
call("WebDriver:NewSession", {"capabilities": {}})
res = {}
call("Marionette:SetContext", {"value": "chrome"})
print(call("WebDriver:ExecuteScript", {"script": "return (async () => { const li = Cc['@mozilla.org/login-manager/loginInfo;1'].createInstance(Ci.nsILoginInfo); li.init('https://example.com', 'https://example.com', null, 'alice@example.com', 'a-long-throwaway-password', 'u', 'p'); await Services.logins.addLoginAsync(li); return 1; })()", "args": []}))
call("Marionette:SetContext", {"value": "content"})
for url in URLS:
    tag = url.split(":")[1].split("?")[0].replace("/", "_")
    for phase in ("on", "off"):
        call("Marionette:SetContext", {"value": "chrome"})
        nav = call("WebDriver:ExecuteScript", {"script": "const gBrowser = Services.wm.getMostRecentWindow('navigator:browser').gBrowser; gBrowser.selectedBrowser.fixupAndLoadURIString(arguments[0], {triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal()}); return 1", "args": [url]})
        call("Marionette:SetContext", {"value": "content"})
        res.setdefault(tag, {})["nav"] = nav
        time.sleep(20 if ('home' in url or 'newtab' in url) else 5)
        if phase == "off":
            args = []
            if tag in ("home", "newtab"):
                import zipfile
                href = call("WebDriver:ExecuteScript", {"script": "return [...document.styleSheets].map(x => x.href).filter(h => /activity-stream/.test(h || ''))", "args": []})["value"][0]
                name = "chrome/browser/builtin-addons/newtab/data/css/" + ("nova/" if "/nova/" in href else "") + "activity-stream.css"
                args = [zipfile.ZipFile(D + "/browser/omni.ja").read(name).decode()]
                res.setdefault(tag, {})["href"] = href
            res.setdefault(tag, {})["stripped"] = call("WebDriver:ExecuteScript", {"script": STRIP, "args": args})
            time.sleep(1)
        m = call("WebDriver:ExecuteScript", {"script": MEASURE, "args": []})
        res.setdefault(tag, {})[phase] = m
        shot = call("WebDriver:TakeScreenshot", {"full": False})
        if isinstance(shot, dict) and "value" in shot:
            open("%s/%s-%s.png" % (OUT, tag, phase), "wb").write(base64.b64decode(shot["value"]))
json.dump(res, open(OUT + "/result.json", "w"), indent=1)
print(json.dumps(res, indent=1))
call("Marionette:Quit", {"flags": ["eForceQuit"]})
time.sleep(3)
if p.poll() is None:
    print("still running pid", p.pid)
