import sys,time; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
def run(s): return cmd("WebDriver:ExecuteScript",{"script":s,"args":[]})["value"]
run("document.getElementById('contentAreaContextMenu').hidePopup(); document.getElementById('tabContextMenu').hidePopup(); PanelUI.hide();")
run("openTrustedLinkIn('https://example.com/', 'current')"); time.sleep(6)
def rect(el):
    return run("let e=%s; let r=e.getOuterScreenRect(); return [r.x,r.y,r.width,r.height,e.state]"%el)
for name,js,el in [
 ("identity","gIdentityHandler._identityIconBox.click(); return 1","document.getElementById('identity-popup')"),
 ("notif","gIdentityHandler._identityPopup.hidePopup(); PopupNotifications.show(gBrowser.selectedBrowser,'x','Test notification text for a doorhanger that is long',null,{label:'Allow',accessKey:'A',callback(){}},[{label:'Block',accessKey:'B',callback(){}}]); return 1","document.getElementById('notification-popup')"),
 ("urlview","document.getElementById('notification-popup').hidePopup(); gURLBar.focus(); gURLBar.value='a'; gURLBar.startQuery(); return 1","document.querySelector('.urlbarView')"),
]:
    try:
        run(js); time.sleep(2.5); print(name, rect(el))
        print(run("return [...document.querySelectorAll('panel[panelopen=true],panel[state=open]')].map(p=>p.id)"))
    except Exception as e: print(name,"ERR",str(e)[:200])
print(run("let r=document.querySelector('.urlbarView').getBoundingClientRect();return [r.left,r.right,r.top,r.bottom]"))
