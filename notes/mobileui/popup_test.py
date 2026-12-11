import sys; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
def js(s,ctx):
    cmd("Marionette:SetContext",{"value":ctx})
    r=cmd("WebDriver:ExecuteScript",{"script":s,"args":[]}); print(r["value"]); return r["value"]
js("Services.prefs.setBoolPref('dom.disable_open_during_load',false); gBrowser.selectedTab=gBrowser.addTrustedTab('data:text/html,<h1>x</h1>'); return new Promise(r=>setTimeout(()=>r(1),2000))","chrome")
def trial(label):
    js("window.open('about:blank','_blank','popup,width=300,height=300,left=0,top=0'); return 1","content")
    js("return new Promise(r=>setTimeout(()=>r(['%s','windows',[...Services.wm.getEnumerator('navigator:browser')].length,'tabs',gBrowser.tabs.length]),2500))"%label,"chrome")
trial("default restriction=%s"%js("return Services.prefs.getIntPref('browser.link.open_newwindow.restriction')","chrome"))
js("Services.prefs.setIntPref('browser.link.open_newwindow.restriction',0); return 1","chrome")
trial("restriction=0")
