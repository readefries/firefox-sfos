import sys; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"content"})
for a in sys.argv[1:]:
    print(cmd("WebDriver:ExecuteScript",{"script":a,"args":[]}))
