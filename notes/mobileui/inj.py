import sys; sys.path.insert(0,'.')
from shot import conn
import base64
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
css=open(sys.argv[2]).read()
js=open('inj.js').read()
cmd("WebDriver:ExecuteScript",{"script":js,"args":[css]})
import time; time.sleep(2)
for a in sys.argv[3:]:
    print(cmd("WebDriver:ExecuteScript",{"script":a,"args":[]}))
r=cmd("WebDriver:TakeScreenshot",{"full":False,"hash":False,"scroll":False})
open(sys.argv[1],"wb").write(base64.b64decode(r["value"]))
