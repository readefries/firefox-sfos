// chrome: load a test page
const w = Services.wm.getMostRecentWindow("navigator:browser");
w.gBrowser.selectedBrowser.loadURI(Services.io.newURI("data:text/html,<body><p id=p>page-copied-text</p><input id=i>"), {
  triggeringPrincipal: Services.scriptSecurityManager.getSystemPrincipal(),
});
return new Promise(r => setTimeout(() => r("loaded"), 3000));
