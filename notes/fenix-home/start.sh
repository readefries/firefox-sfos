#!/bin/sh
# headless run on device with marionette 2848 forwarded to localhost:2848
ssh sailfish.usb 'P=$(cat ~/ffsfos-fenix-home/pid 2>/dev/null); [ -n "$P" ] && kill $P; sleep 2; mkdir -p ~/ffsfos-fenix-home/profile'
scp -q user.js run.sh sailfish.usb:ffsfos-fenix-home/ 
ssh sailfish.usb 'cp ~/ffsfos-fenix-home/user.js ~/ffsfos-fenix-home/profile/; chmod +x ~/ffsfos-fenix-home/run.sh; rm -rf ~/ffsfos-fenix-home/profile/startupCache; cd ~/ffsfos-fenix-home; MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 MOZ_HEADLESS=1 nohup ./run.sh --marionette > out.log 2>&1 < /dev/null & echo $! > ~/ffsfos-fenix-home/pid'
[ -f fwd.pid ] && kill $(cat fwd.pid) 2>/dev/null
ssh -f -N -L 2848:127.0.0.1:2848 sailfish.usb
sleep 25
