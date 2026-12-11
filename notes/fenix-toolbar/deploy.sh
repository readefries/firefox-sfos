#!/bin/sh
# patch working-tree CSS into the private device install and (re)start headless
cd $(dirname $0)
F=/home/readefries/git/foss/firefox/browser
P=$(ssh sailfish.usb 'ps aux | grep "[f]enix-toolbar/profile" | sed "s/^[a-z]* *//" | cut -d" " -f1')
for p in $P; do ssh sailfish.usb "kill $p"; done
sleep 2
python3 ../mobileui/patch_omni.py omni_dev.ja chrome/browser/skin/classic/browser/browser-shared.css $F/themes/shared/browser-shared.css
python3 ../mobileui/patch_omni.py omni_dev.ja chrome/browser/skin/classic/browser/customizableui/panelUI-shared.css $F/themes/shared/customizableui/panelUI-shared.css
ssh sailfish.usb 'cat > ~/ffsfos-fenix-toolbar/firefox/browser/omni.ja' < omni_dev.ja
ssh sailfish.usb 'rm -rf ~/ffsfos-fenix-toolbar/profile/startupCache'
ssh sailfish.usb "cd ~/ffsfos-fenix-toolbar; MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=361 MOZ_HEADLESS_HEIGHT=795 nohup ./run.sh --marionette $* > out.log 2>&1 &"
sleep 25
