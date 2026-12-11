import sys,time,base64; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
def run(s): return cmd("WebDriver:ExecuteScript",{"script":s,"args":[]})["value"]
run("window.resizeTo(361,795)")
time.sleep(2)
print(run("return [innerWidth, document.getElementById('nav-bar-overflow-button').getBoundingClientRect().width, document.getElementById('urlbar-container').getBoundingClientRect().right]"))
for name,url in [("home","about:home"),("prefs","about:preferences"),("addons","about:addons"),("config","about:config")]:
    run("gBrowser.selectedTab=gBrowser.addTab('%s',{triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});"%url)
    time.sleep(5)
    cmd("Marionette:SetContext",{"value":"content"})
    print(name, cmd("WebDriver:ExecuteScript",{"script":"return [innerWidth,document.documentElement.scrollWidth]","args":[]})["value"])
    cmd("Marionette:SetContext",{"value":"chrome"})
    r=cmd("WebDriver:TakeScreenshot",{"full":False,"hash":False,"scroll":False})
    open("a_%s.png"%name,"wb").write(base64.b64decode(r["value"]))
