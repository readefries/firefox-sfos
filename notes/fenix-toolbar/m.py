import sys,json,base64
sys.path.insert(0,'/home/readefries/git/foss/firefox-sfos/notes/mobileui')
import shot
def sess():
    c=shot.conn(2858); c("WebDriver:NewSession",{"capabilities":{}}); c("Marionette:SetContext",{"value":"chrome"}); return c
def js(c,s,*a):
    return c("WebDriver:ExecuteScript",{"script":s,"args":list(a)})["value"]
def png(c,name):
    r=c("WebDriver:TakeScreenshot",{"full":False,"hash":False,"scroll":False}); open(name,"wb").write(base64.b64decode(r["value"]))
