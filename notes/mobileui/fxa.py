import sys; sys.path.insert(0,'.')
from shot import conn
import base64
cmd=conn(); cmd("WebDriver:NewSession",{"capabilities":{}})
cmd("Marionette:SetContext",{"value":"chrome"})
def js(s):
    r=cmd("WebDriver:ExecuteScript",{"script":s,"args":[]}); print(r["value"]); return r["value"]
js("""
gBrowser.selectedTab = gBrowser.addTrustedTab('about:preferences#sync');
return new Promise(r=>setTimeout(()=>r([gBrowser.currentURI.spec, [...Services.wm.getEnumerator(null)].map(w=>w.location.href)]),4000))""")
js("""
let d=gBrowser.selectedBrowser.contentDocument;
let l=[...d.querySelectorAll('*')].filter(e=>/sign in|sign-in|signin/i.test(e.id+' '+(e.getAttribute('data-l10n-id')||'')));
let sr=[]; (function walk(n){ if(n.shadowRoot) walk(n.shadowRoot); for(let c of n.children||[]) walk(c); if(/sign-in|signin|sign_in/i.test((n.id||'')+(n.getAttribute&&n.getAttribute('data-l10n-id')||'')+(n.getAttribute&&n.getAttribute('id')||''))) sr.push(n.localName+'#'+n.id+' '+(n.getAttribute('data-l10n-id')||''))})(d.body||d);
return sr""")
js("""
let d=gBrowser.selectedBrowser.contentDocument;
let el=null; (function walk(n){ if(n.shadowRoot) walk(n.shadowRoot); for(let c of n.children||[]) walk(c); if(n.localName=='moz-box-link' && n.getAttribute('data-l10n-id')=='sync-signedout-account-signin-4') el=n})(d.body);
if(!el) return 'nolink';
let a=el.shadowRoot?.querySelector('a,button')||el;
a.click();
return new Promise(r=>setTimeout(()=>r([gBrowser.tabs.length, gBrowser.currentURI.spec.slice(0,200), [...Services.wm.getEnumerator(null)].map(w=>w.location.href)]),8000))""")
