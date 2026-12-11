#!/bin/sh
# re-patch the device omni.ja files with the working-tree browser CSS/CustomizableUI and restart headless
cd $(dirname $0)
F=/home/readefries/git/foss/firefox/browser
P=$(ssh sailfish.usb 'ps aux | grep "[m]obileui/profile" | grep -v contentproc | sed "s/^[a-z]* *//" | cut -d" " -f1')
for p in $P; do ssh sailfish.usb "kill $p"; done
sleep 3
python3 patch_omni.py omni_dev.ja chrome/browser/skin/classic/browser/browser-shared.css $F/themes/shared/browser-shared.css
python3 patch_omni.py omni_toolkit.ja moz-src/browser/components/customizableui/CustomizableUI.sys.mjs $F/components/customizableui/CustomizableUI.sys.mjs
ssh sailfish.usb 'cat > ~/ffsfos-mobileui/firefox/browser/omni.ja' < omni_dev.ja
ssh sailfish.usb 'cat > ~/ffsfos-mobileui/firefox/omni.ja' < omni_toolkit.ja
ssh sailfish.usb 'rm -rf ~/ffsfos-mobileui/profile/startupCache'
[ -n "$NOSTART" ] || ./start.sh
