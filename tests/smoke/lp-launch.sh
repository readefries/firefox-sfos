#!/bin/sh
# Starts a visible dev copy with an isolated profile and the link-actions test page; prints the PID.
# Run under flock /tmp/phone.lock on the phone: lp-launch.sh <page.html>
D=$HOME/ffsfos
P=$HOME/ffsfos-lp/profile
rm -rf $P; mkdir -p $P
export MOZ_LOG MOZ_LOG_FILE MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 SFOS_PROFILE=$P
cd $D
nohup ./dev-run.sh --marionette --no-remote about:blank > $HOME/ffsfos-lp/out.log 2>&1 </dev/null &
echo $!
