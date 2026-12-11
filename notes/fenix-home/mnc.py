import sys, base64, json
sys.path.insert(0, "../mobileui")
from shot import conn
# usage: mnc.py out.png ctx(chrome|content) 'js' ...  (js is a function body; last value printed)
def main():
    cmd = conn(2848)
    cmd("WebDriver:NewSession", {"capabilities": {}})
    out, ctx = sys.argv[1], sys.argv[2]
    cmd("Marionette:SetContext", {"value": ctx})
    for a in sys.argv[3:]:
        print(json.dumps(cmd("WebDriver:ExecuteScript", {"script": a, "args": []})))
    if out != "-":
        r = cmd("WebDriver:TakeScreenshot", {"full": False, "hash": False, "scroll": False})
        open(out, "wb").write(base64.b64decode(r["value"]))
main()
