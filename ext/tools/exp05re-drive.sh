#!/bin/sh
# Runs on the phone: exp05re-drive.sh <tag> <config 0-3> [scenarios]. Fresh browser per run so that our window is in front
# (other agents share the screen); kills only the PID it started.
cd $HOME/ffsfos-ext05re
TAG=$1; CFG=$2; SC=${3:-abcde}
[ -f $TAG.pid ] && kill $(cat $TAG.pid) 2>/dev/null; sleep 3
rm -f $TAG.err $TAG.moz.log*
./exp05re-run.sh $TAG
sleep 25
python3 exp05re.py $TAG $SC $CFG
kill $(cat $TAG.pid) 2>/dev/null
