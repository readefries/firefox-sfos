import sys,time
from common import *
ctx("chrome"); run("window.resizeTo(361,795)"); time.sleep(1)
JS="""
const pc=document.querySelector(".pane-container"); const lim=(pc?pc.getBoundingClientRect().right:innerWidth)+0.5, out=[];
function walk(n){for(const e of n.querySelectorAll('*')){const r=e.getBoundingClientRect(); if(r.width&&r.right>lim&&r.left<lim&&getComputedStyle(e).visibility!='hidden'&&!e.closest('[hidden]')){let o=false;for(let p=e.parentElement||e.getRootNode().host;p;p=p.parentElement||p.getRootNode().host){const ov=getComputedStyle(p).overflowX;if(ov!='visible'&&p!=document.documentElement&&p.getBoundingClientRect().right<=lim){o=true;break}} if(!o)out.push(e.localName+'#'+e.id+' '+Math.round(r.left)+'-'+Math.round(r.right));} if(e.shadowRoot)walk(e.shadowRoot)}}
walk(document);
const sc=document.scrollingElement; return [innerWidth,sc.scrollWidth,out.slice(0,15)];
"""
for url in sys.argv[1:]:
    opentab(url); print(url, run(JS))
