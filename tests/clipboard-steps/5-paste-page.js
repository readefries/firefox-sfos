// chrome: paste into the focused page input
const w = Services.wm.getMostRecentWindow("navigator:browser");
w.gBrowser.selectedBrowser.focus();
w.goDoCommand("cmd_paste");
return new Promise(r => setTimeout(() => r("pasted"), 1000));
