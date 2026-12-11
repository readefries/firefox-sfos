import sys; sys.path.insert(0,'.')
from shot import conn
import base64
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
def js(s):
    r=cmd("WebDriver:ExecuteScript",{"script":s,"args":[]}); print(r["value"]); return r["value"]
def shot(n):
    r=cmd("WebDriver:TakeScreenshot",{"full":False,"hash":False,"scroll":False}); open(n,"wb").write(base64.b64decode(r["value"]))
sp="Services.scriptSecurityManager.getSystemPrincipal()"
js(f"gBrowser.addTab('about:preferences',{{triggeringPrincipal:{sp}}}); gBrowser.addTab('about:config',{{triggeringPrincipal:{sp}}}); document.getElementById('new-tab-button').click(); return new Promise(r=>setTimeout(()=>r(gBrowser.tabs.length),2500))")
shot("tabs_a.png")
js("document.getElementById('alltabs-button').click(); return new Promise(r=>setTimeout(()=>{let p=document.getElementById('allTabsMenu-allTabsView').closest('panel'); let rc=p.getOuterScreenRect(); r([p.state,rc.x,rc.y,rc.width,rc.height,[...document.querySelectorAll('#allTabsMenu-allTabsView .all-tabs-button')].map(b=>b.getAttribute('label'))])},2500))")
js("[...document.querySelectorAll('#allTabsMenu-allTabsView .all-tabs-button')][1].click(); return new Promise(r=>setTimeout(()=>r([gBrowser.tabs.indexOf(gBrowser.selectedTab), gBrowser.currentURI.spec]),1500))")
js("document.getElementById('alltabs-button').click(); return new Promise(r=>setTimeout(()=>{[...document.querySelectorAll('#allTabsMenu-allTabsView .all-tabs-close-button')][3].click(); setTimeout(()=>r(gBrowser.tabs.length),1000)},2500))")
