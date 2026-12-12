#!/usr/bin/env python3
# Phone: Copy from the selection sheet, then dismissal by tapping outside it (see lptest.py).
import json, subprocess, sys, time
sys.argv = [sys.argv[0], "text"]
exec(open(__file__.replace("lptest2", "lptest")).read().split("navigate()\nif sys.argv")[0])
navigate()
run("document.getElementById('contentAreaContextMenu').hidePopup(); return 1", "chrome")
x, y = point("text")
subprocess.run([sys.executable, TAP, str(x), str(y), HOLD], check=True)
time.sleep(1.2)
print("sheet", run(STATE, "chrome"))
print("copy ->", run("""
  const item = document.getElementById("context-copy");
  const clip = Cc["@mozilla.org/widget/clipboard;1"].getService(Ci.nsIClipboard);
  Cc["@mozilla.org/widget/clipboardhelper;1"].getService(Ci.nsIClipboardHelper).copyString("old");
  document.getElementById("contentAreaContextMenu").activateItem(item);
  return new Promise(r => setTimeout(() => {
    const t = Cc["@mozilla.org/widget/transferable;1"].createInstance(Ci.nsITransferable);
    t.init(null); t.addDataFlavor("text/plain");
    try {
      clip.getData(t, Ci.nsIClipboard.kGlobalClipboard, null);
      let d = {}; t.getTransferData("text/plain", d); r(d.value.QueryInterface(Ci.nsISupportsString).data);
    } catch (e) { r("ERR " + e); }
  }, 500));""", "chrome"))
subprocess.run([sys.executable, TAP, str(x), str(y), HOLD], check=True)
time.sleep(1.2)
lx, ly = point("link")
subprocess.run([sys.executable, TAP, str(lx), str(ly), "80"], check=True)
time.sleep(1.5)
print("after outside tap", run(STATE, "chrome"), run("return [location.href, getSelection().toString()]", "content"))
