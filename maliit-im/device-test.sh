#!/bin/sh
# Runs on the device: test-entry with the maliit IM module.
# Usage: device-test.sh [seconds] [entry|manual] [VAR=value ...]
D=$HOME/ffsfos/firefox
export LD_LIBRARY_PATH=$D/sfoslib:$D
export XDG_RUNTIME_DIR=/run/user/100000
export WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland
export GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$HOME/ffsfos/test/immodules.cache
export MALIIT_IM_LOG=$HOME/ffsfos/test/maliit-im.log
secs=${1:-12}
mode=${2:-entry}
shift 2
for kv in "$@"; do export "$kv"; done
: > "$MALIIT_IM_LOG"
exec $HOME/ffsfos/test/test-entry "$secs" "$mode"
