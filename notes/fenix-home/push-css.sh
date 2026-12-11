#!/bin/sh
# patch the newtab CSS in the device test install's browser/omni.ja and restart
cd $(dirname $0)
D=../../obj-sfos/dist/bin/browser/chrome/browser/builtin-addons/newtab/data/css
cat > patch_omni.py <<'PY'
import sys, zipfile, shutil
src = sys.argv[1]
repl = dict(zip(sys.argv[2::2], sys.argv[3::2]))
zin = zipfile.ZipFile(src)
out = src + ".new"
zout = zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED)
for i in zin.infolist():
    data = open(repl[i.filename], "rb").read() if i.filename in repl else zin.read(i.filename)
    zout.writestr(i, data, compress_type=i.compress_type)
zout.close(); shutil.move(out, src)
PY
scp -q patch_omni.py $D/activity-stream.css sailfish.usb:ffsfos-fenix-home/
scp -q $D/nova/activity-stream.css sailfish.usb:ffsfos-fenix-home/nova-as.css
ssh sailfish.usb 'cd ~/ffsfos-fenix-home; P=chrome/browser/builtin-addons/newtab/data/css; python3 patch_omni.py firefox/browser/omni.ja $P/activity-stream.css activity-stream.css $P/nova/activity-stream.css nova-as.css'
