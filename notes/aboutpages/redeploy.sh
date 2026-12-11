#!/bin/sh
# patch CSS from the working tree into ~/ffsfos-aboutpages omni.ja files and restart headless (port 2838)
cd $(dirname $0)
F=/home/readefries/git/foss/firefox
PIDF=$(ssh sailfish.usb 'cat ~/ffsfos-aboutpages/pid 2>/dev/null')
[ -n "$PIDF" ] && ssh sailfish.usb "kill $PIDF" ; sleep 3
python3 patch_omni.py omni_dev.ja chrome/browser/skin/classic/browser/preferences/preferences.css $F/browser/themes/shared/preferences/preferences.css
python3 patch_omni.py omni_toolkit.ja chrome/toolkit/content/mozapps/extensions/aboutaddons.css $F/toolkit/mozapps/extensions/content/aboutaddons.css
for x in chrome/browser/content/browser/aboutlogins/components/login-item.css=browser/components/aboutlogins/content/components/login-item.css chrome/browser/content/browser/aboutlogins/aboutLogins.css=browser/components/aboutlogins/content/aboutLogins.css "$@"; do python3 patch_omni.py omni_dev.ja ${x%%=*} $F/${x#*=}; done
ssh sailfish.usb 'cat > ~/ffsfos-aboutpages/firefox/browser/omni.ja' < omni_dev.ja
ssh sailfish.usb 'cat > ~/ffsfos-aboutpages/firefox/omni.ja' < omni_toolkit.ja
ssh sailfish.usb 'rm -rf ~/ffsfos-aboutpages/profile/startupCache; cd ~/ffsfos-aboutpages; MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=1032 MOZ_HEADLESS_HEIGHT=2272 nohup ./run.sh --marionette > out.log 2>&1 & echo $! > pid'
sleep 20
