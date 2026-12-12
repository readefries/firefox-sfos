#!/bin/sh
# Runs on the phone under flock: toggles window.fullScreen and records what the compositor reports (WAYLAND_DEBUG) and what Gecko thinks.
W=$HOME/ffsfos-ext0108
cd $W; rm -f fs.* 
WLDEBUG=1 FTLOG=Widget:5 sh ./dev-ext-run.sh fs about:blank
PID=$(cat fs.pid)
python3 - <<'E'
import sys, time, json
sys.path.insert(0, ".")
import mnx
call, run = mnx.conn()
st = "return [window.fullScreen, window.windowState, window.outerWidth, window.outerHeight, window.screen.width, window.screen.height]"
time.sleep(5)
print("initial", run(st, "chrome"), flush=True)
run("window.fullScreen = true", "chrome")
for t in (0.1, 0.5, 1, 2):
    time.sleep(t); print("fullscreen +%.1f" % t, run(st, "chrome"), flush=True)
run("window.fullScreen = false", "chrome")
time.sleep(1.5); print("restored", run(st, "chrome"), flush=True)
E
kill $PID; sleep 3; kill -0 $PID 2>/dev/null && kill -9 $PID
echo "--- xdg set_fullscreen / unset_fullscreen / toplevel configure states"
grep -n "set_fullscreen\|unset_fullscreen\|xdg_toplevel.*configure\|wm_capabilities\|set_maximized\|xdg_wm_base" fs.err | cut -c1-200 | head -60
echo "--- widget log"
grep -a -n "Fullscreen\|fullscreen\|FullScreen" fs.moz.log.moz_log | cut -c1-200 | head -40
