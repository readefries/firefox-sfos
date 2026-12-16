// chrome: copy the page selection with the browser command, read it back, paste into the URL bar
const w = Services.wm.getMostRecentWindow("navigator:browser");
const sleep = ms => new Promise(r => setTimeout(r, ms));
w.gBrowser.selectedBrowser.focus();
w.goDoCommand("cmd_copy");
return (async () => {
  await sleep(1500);
  const t = Cc["@mozilla.org/widget/transferable;1"].createInstance(Ci.nsITransferable);
  t.init(null);
  t.addDataFlavor("text/plain");
  Services.clipboard.getData(t, Ci.nsIClipboard.kGlobalClipboard);
  const d = {};
  let read;
  try {
    t.getTransferData("text/plain", d);
    read = d.value.QueryInterface(Ci.nsISupportsString).data;
  } catch (e) {
    read = "ERR " + e.result;
  }
  w.gURLBar.focus();
  w.gURLBar.select();
  w.goDoCommand("cmd_paste");
  await sleep(500);
  return { read, urlbar: w.gURLBar.value };
})();
