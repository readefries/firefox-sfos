import sys,time,json; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
def run(s): return cmd("WebDriver:ExecuteScript",{"script":s,"args":[]})["value"]
print("win", run("return [innerWidth,innerHeight,screenX,screenY,screen.availWidth,screen.availHeight]"))
def rect(id):
    return run("let e=document.getElementById('%s'); let r=e.getOuterScreenRect(); return [r.x,r.y,r.width,r.height, e.state]"%id)
tests=[
 ("appmenu","PanelUI.show(); return 1","appMenu-popup"),
 ("tabctx","PanelUI.hide(); document.getElementById('tabContextMenu').openPopup(gBrowser.selectedTab,'after_start'); return 1","tabContextMenu"),
 ("pageinfo","document.getElementById('tabContextMenu').hidePopup(); document.getElementById('contentAreaContextMenu').openPopupAtScreen(200,500,true); return 1","contentAreaContextMenu"),
 ("urlview","document.getElementById('contentAreaContextMenu').hidePopup(); gURLBar.focus(); gURLBar.value='a'; gURLBar.startQuery(); return 1","urlbar-results"),
 ("identity","gURLBar.view.close(); gURLBar.blur(); document.getElementById('identity-icon-box').click(); return 1","identity-popup"),
 ("notif","gURLBar.view.close(); gIdentityHandler._identityPopup.hidePopup(); PopupNotifications.show(gBrowser.selectedBrowser,'x','Test notification text for a doorhanger',null,{label:'Allow',accessKey:'A',callback(){}},[{label:'Block',accessKey:'B',callback(){}}]); return 1","notification-popup"),
]
for name,js,id in tests:
    try:
        run(js); time.sleep(2.5)
        print(name, rect(id))
    except Exception as e: print(name,"ERR",str(e)[:150])
