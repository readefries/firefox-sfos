import time
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
def ctx(c): cmd("Marionette:SetContext",{"value":c})
def run(s,args=None): return cmd("WebDriver:ExecuteScript",{"script":s,"args":args or []})["value"]
def opentab(url):
    ctx("chrome")
    run("gBrowser.selectedTab=gBrowser.addTab('%s',{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});"%url)
    time.sleep(5)
    h=cmd("WebDriver:GetWindowHandles")
    cmd("WebDriver:SwitchToWindow",{"handle":h[-1]})
    ctx("content")
