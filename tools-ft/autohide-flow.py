#!/usr/bin/env python3
# Runs on the phone next to mn.py: exercises every way the auto-hidden toolbox comes back.
import mn

c = mn.conn()
c("WebDriver:NewSession", {"capabilities": {}})
c("Marionette:SetContext", {"value": "chrome"})


def ch(s):
    return c("WebDriver:ExecuteScript", {"script": "return (async()=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));"
              "const st=()=>document.documentElement.getAttribute('phone-autohide');" + s + "})()", "args": []})["value"]


def cont(s):
    c("Marionette:SetContext", {"value": "content"})
    r = c("WebDriver:ExecuteScript", {"script": s, "args": []})
    c("Marionette:SetContext", {"value": "chrome"})
    return r


URL = "file:///home/defaultuser/ffsfos-lp/scroll-page.html"
P = "{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()}"


def hide():
    cont("window.scrollTo(0,0); return 1")
    ch("await sleep(700)")
    cont("window.scrollBy(0,400); return 1")
    return ch("await sleep(900); return st()")


ch("gBrowser.selectedBrowser.loadURI(Services.io.newURI('%s'),%s); await sleep(3000)" % (URL, P))
print("scroll down hides:", hide())
print("scroll up peeks:", cont("window.scrollBy(0,-60);return 1") and ch("await sleep(800); return st()"))
print("scroll down again hides:", cont("window.scrollBy(0,100);return 1") and ch("await sleep(800); return st()"))
print("handle click peeks:", ch("document.getElementById('phone-autohide-handle').click(); await sleep(400); return st()"))
print("scroll down after handle hides:", cont("window.scrollBy(0,100);return 1") and ch("await sleep(800); return st()"))
print("urlbar focus shows (expect None) and blocks hiding:",
      ch("gURLBar.focus(); await sleep(600); return st()"),
      cont("window.scrollBy(0,100);return 1") and ch("await sleep(800); let a=st(); gURLBar.blur(); await sleep(300); return a"))
print("hide again:", hide())
print("context sheet (state, popup bottom, toolbox top):", ch("""
  const {PhoneLayout}=ChromeUtils.importESModule('moz-src:///browser/components/customizableui/PhoneLayout.sys.mjs');
  const m=document.getElementById('contentAreaContextMenu');
  PhoneLayout.openContextMenu(m,new PointerEvent('contextmenu',{screenX:20,screenY:20}));
  for(let i=0;i<20&&m.state!='open';i++) await sleep(200); await sleep(400);
  let r=m.getBoundingClientRect(), t=document.getElementById('navigator-toolbox').getBoundingClientRect();
  let out=[st(),m.state,r.bottom,t.top]; m.hidePopup(); await sleep(500); return out"""))
print("hide again:", hide())
print("load start shows (expect None):", ch("gBrowser.selectedBrowser.loadURI(Services.io.newURI('%s?2'),%s); await sleep(100); let a=st(); await sleep(2500); return a" % (URL, P)))
print("hide again:", hide())
print("tab select shows (expect None):", ch("""let t=gBrowser.addTab('about:blank',%s); gBrowser.selectedTab=t; await sleep(1200); let a=st();
  gBrowser.removeTab(t); await sleep(800); return [a, st()]""" % P))
