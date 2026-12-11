import sys,time
from common import *
ctx("chrome"); run("window.resizeTo(361,795)"); time.sleep(1)
opentab(sys.argv[1])
JS="""
function find(root,s){let n=root;for(const x of s.split('>>')){n=(n.shadowRoot||n).querySelector(x.trim());if(!n)return null;}return n}
return arguments[0].map(s=>{const e=find(document,s); if(!e)return s+': none'; const r=e.getBoundingClientRect(); return s+': x'+Math.round(r.left)+' w'+Math.round(r.width)+' y'+Math.round(r.top)+' h'+Math.round(r.height)+' sw'+e.scrollWidth+' cw'+e.clientWidth});
"""
print("\n".join(run(JS,[sys.argv[2:]])))
