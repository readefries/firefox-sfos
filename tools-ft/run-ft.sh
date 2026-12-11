#!/bin/sh
# usage: run-ft.sh <page> [extra env assignments via env]; starts Firefox in ~/ffsfos-ft, writes pid file
cd $HOME/ffsfos-ft
[ -f pid ] && kill $(cat pid) 2>/dev/null; sleep 2
rm -f moz.log*
LD_PRELOAD=$PWD/libsegv.so MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 WAYLAND_DEBUG=1 MOZ_LOG=${FTLOG:-sync,Widget:5} ./run.sh --marionette "$@" >out.log 2>wl.log </dev/null &
echo $! > pid
