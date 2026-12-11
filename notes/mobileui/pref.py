import sys; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
print(cmd("WebDriver:ExecuteScript",{"script":sys.argv[1],"args":[]}))
