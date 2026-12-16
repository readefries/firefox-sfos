import sys
sys.argv = ["x", "dbg", "z"]
exec(open("exp05re.py").read().split("CFGS = ")[0])
print(ch("return Services.prefs.getBoolPref('browser.urlbar.suggest.history')"))
tap(*cen("document.getElementById('urlbar-input')")); time.sleep(2.5)
print(ch("gURLBar.search('fire'); return 1")); time.sleep(3)
print(ch("return [gURLBar.view.isOpen, gURLBar.view.panel && gURLBar.view.panel.state, gURLBar.view.visibleRowCount, gURLBar.value]"))
print(ch("return gURLBar.view.panel ? gURLBar.view.panel.getBoundingClientRect().height : -1"))
subprocess.run("sg privileged -c \"dbus-send --session --print-reply --dest=org.nemomobile.lipstick /org/nemomobile/lipstick/screenshot org.nemomobile.lipstick.saveScreenshot string:%s/d3.png\" >/dev/null 2>&1" % W, shell=True)
