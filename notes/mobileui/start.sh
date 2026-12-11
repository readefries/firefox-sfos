#!/bin/sh
# usage: start.sh [extra firefox args]; headless 1032x2272 run with marionette
ssh sailfish.usb "cd ~/ffsfos-mobileui; MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=1032 MOZ_HEADLESS_HEIGHT=2272 nohup ./run.sh --marionette $* > out.log 2>&1 & echo \$! > pid"
sleep 25
