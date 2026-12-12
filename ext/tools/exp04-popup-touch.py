#!/usr/bin/env python3
# Runs on the phone under flock (ssh sailfish.usb 'python3 ~/ffsfos-ext0108/exp04-popup-touch.py'): opens a menu popup and taps an item
# with a real touch (tap.py via /dev/input/event5), with WAYLAND_DEBUG and widget logging. See ext/04, ext/05.
import json, os, signal, subprocess, sys, time
W = os.path.expanduser("~/ffsfos-ext0108")
sys.path.insert(0, W)
import mnx

MODE = sys.argv[1] if len(sys.argv) > 1 else "appmenu"
subprocess.run(["sh", W + "/dev-ext-run.sh", "tp"], env=dict(os.environ, WLDEBUG="1", FTLOG="Widget:5"), cwd=W)
pid = int(open(W + "/tp.pid").read())


def tap(x, y, hold=80):
    subprocess.run(["python3", W + "/tap.py", str(int(x)), str(int(y)), str(hold)])


try:
    call, run = mnx.conn()
    time.sleep(6)
    print("window", run("return [window.outerWidth,window.outerHeight,window.mozInnerScreenX,window.mozInnerScreenY,window.devicePixelRatio,gBrowser.tabs.length]", "chrome"), flush=True)
    if MODE == "appmenu":
        run("PanelUI.show()", "chrome")
    else:
        run("document.getElementById('tabContextMenu') && (document.getElementById('tabContextMenu').openPopup(gBrowser.selectedTab, 'after_start'))", "chrome")
    time.sleep(2)
    info = run("""
      const out = [];
      for (const p of document.querySelectorAll('panel[panelopen=true], menupopup[state=open], panel[state=open]')) {
        const r = p.getOuterScreenRect();
        out.push([p.id, p.state, r.x, r.y, r.width, r.height]);
      }
      return out;""", "chrome")
    print("open popups (screen css px)", info, flush=True)
    items = run("""
      const out = [];
      const p = document.querySelector('panel[panelopen=true], menupopup[state=open], panel[state=open]');
      if (!p) return out;
      for (const b of p.querySelectorAll('toolbarbutton, menuitem')) {
        const r = b.getBoundingClientRect();
        if (r.width && r.height) out.push([b.id, b.getAttribute('label') || b.textContent.trim().slice(0, 20),
          Math.round((window.mozInnerScreenX + r.x + r.width / 2) * window.devicePixelRatio),
          Math.round((window.mozInnerScreenY + r.y + r.height / 2) * window.devicePixelRatio)]);
      }
      return out.slice(0, 12);""", "chrome")
    print("items (device px)", json.dumps(items), flush=True)
    target = None
    for i in items:
        if i[0] in ("appMenu-new-tab-button", "context_openANewTab", "appMenu-new-tab-button2"):
            target = i
            break
    if target is None and items:
        target = items[0]
    print("target", target, flush=True)
    mark = subprocess.run("wc -l < %s/tp.err" % W, shell=True, capture_output=True, text=True).stdout.strip()
    print("log mark", mark, flush=True)
    if target:
        tap(target[2], target[3])
        time.sleep(2)
    print("after tap", run("return [gBrowser.tabs.length, document.querySelectorAll('panel[panelopen=true], menupopup[state=open]').length]", "chrome"), flush=True)
finally:
    os.kill(pid, signal.SIGTERM)
    time.sleep(3)
    try:
        os.kill(pid, 0)
        os.kill(pid, signal.SIGKILL)
    except OSError:
        pass
print("--- touch/keyboard/popup protocol lines after the mark")
subprocess.run("sed -n '%d,$p' %s/tp.err | grep -a 'wl_touch\\|wl_keyboard.*\\(enter\\|leave\\)\\|xdg_popup\\|wl_pointer.*\\(enter\\|leave\\|button\\)' | cut -c1-170 | head -80" % (int(mark) + 1, W), shell=True)
print("--- widget log")
subprocess.run("grep -a 'OnTouchEvent\\|RedirectTouch\\|FocusOut\\|FocusIn\\|Rollup\\|rollup' %s/tp.moz.log.moz_log | cut -c1-200 | tail -40" % W, shell=True)
