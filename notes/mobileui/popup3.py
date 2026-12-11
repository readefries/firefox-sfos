import sys; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
def js(s,ctx):
    cmd("Marionette:SetContext",{"value":ctx})
    r=cmd("WebDriver:ExecuteScript",{"script":s,"args":[]}); return r["value"]
print(js("for (let w of [...Services.wm.getEnumerator('navigator:browser')]) if (w.document.documentElement.hasAttribute('popup-window')) w.close(); return new Promise(r=>setTimeout(()=>r([...Services.wm.getEnumerator('navigator:browser')].length),1500))","chrome"))
print(js("return [Services.prefs.getIntPref('browser.link.open_newwindow.restriction'), gBrowser.tabs.length]","chrome"))
js("window.open('about:blank#p','_blank','popup,width=300,height=300,left=0,top=0'); return 1","content")
print(js("return new Promise(r=>setTimeout(()=>r([[...Services.wm.getEnumerator('navigator:browser')].length, gBrowser.tabs.length, gBrowser.currentURI.spec]),2500))","chrome"))
