import sys; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
def js(s,ctx):
    cmd("Marionette:SetContext",{"value":ctx})
    r=cmd("WebDriver:ExecuteScript",{"script":s,"args":[]}); return r["value"]
js("Services.prefs.setIntPref('browser.link.open_newwindow.restriction',0); return 1","chrome")
print(js("return Services.prefs.getIntPref('browser.link.open_newwindow.restriction')","chrome"))
js("window.open('about:blank','_blank','popup,width=300,height=300,left=0,top=0'); return 1","content")
print(js("return new Promise(r=>setTimeout(()=>r([[...Services.wm.getEnumerator('navigator:browser')].map(w=>w.location.href+' '+w.innerWidth+'x'+w.innerHeight+' popup='+w.document.documentElement.hasAttribute('popup-window')),gBrowser.tabs.length]),2500))","chrome"))
