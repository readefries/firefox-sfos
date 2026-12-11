import sys; sys.path.insert(0,'.')
from shot import conn
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
cmd("WebDriver:ExecuteScript",{"script":"window.resizeTo(361,795)","args":[]})
cmd("Marionette:SetContext",{"value":"content"})
cmd("WebDriver:Navigate",{"url":"data:text/html,<meta name=viewport content='width=800'><body style='width:800px'>x"})
print(cmd("WebDriver:ExecuteScript",{"script":"return [innerWidth,visualViewport.scale,visualViewport.width,devicePixelRatio]","args":[]}))
