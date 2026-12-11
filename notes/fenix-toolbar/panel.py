from m import *
import time,sys
c=sess()
js(c,"window.resizeTo(361,795); for(let p of document.querySelectorAll('panel')) p.hidePopup()")
time.sleep(1)
what=sys.argv[1]
js(c,{"app":"PanelUI.show()","ext":"document.getElementById('unified-extensions-button').click()","ba":"document.getElementById('t_fenix-browser-action').querySelector('.toolbarbutton-1, toolbarbutton')?.click() ?? document.getElementById('t_fenix-browser-action').click()"}[what])
time.sleep(4)
print(js(c,"""let ps=[...document.querySelectorAll('panel')].filter(p=>p.state=='open');let r=e=>{let b=e.getBoundingClientRect();return [Math.round(b.x),Math.round(b.y),Math.round(b.width),Math.round(b.height)]};return ps.map(p=>[p.id,'scr',p.screenX-window.screenX,p.screenY-window.screenY,r(p),[...p.querySelectorAll('panelview')].filter(v=>v.getBoundingClientRect().width).map(v=>v.id+JSON.stringify(r(v))),window.innerWidth,window.innerHeight])"""))
