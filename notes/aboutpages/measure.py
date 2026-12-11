import sys,time,base64
from common import *
ctx("chrome"); run("window.resizeTo(361,795)"); time.sleep(2)
JS="""
const de=document.documentElement; const out=[];
const root=document.scrollingElement||de;
for(const e of document.querySelectorAll('*')){const r=e.getBoundingClientRect(); if(r.width&&r.right>innerWidth+1&&getComputedStyle(e).visibility!='hidden')out.push((e.localName+'#'+e.id+'.'+(e.className&&e.className.baseVal==undefined?e.className:'')).slice(0,60)+' '+Math.round(r.left)+'-'+Math.round(r.right));}
return [innerWidth,root.scrollWidth,out.slice(0,12)];
"""
pages=sys.argv[1].split(",") ; extra=sys.argv[2] if len(sys.argv)>2 else ""
for url in pages:
    opentab(url)
    if extra: print(run(extra))
    print(url, run(JS))
    ctx("chrome")
    r=cmd("WebDriver:TakeScreenshot",{"full":False,"hash":False,"scroll":False})
    open("s_%s.png"%url.replace(":","_").replace("#","_"),"wb").write(base64.b64decode(r["value"]))
