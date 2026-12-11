#!/bin/sh
# Runs on the device: real Firefox + im-maliit.so + mock server + page listener.
T=$HOME/ffsfos/test
D=$HOME/ffsfos/firefox
export LD_LIBRARY_PATH=$D/sfoslib:$D
dbus-send --system --dest=com.nokia.mce /com/nokia/mce/request com.nokia.mce.request.req_display_state_on
dbus-send --system --dest=com.nokia.mce /com/nokia/mce/request com.nokia.mce.request.req_display_blanking_pause
rm -f $T/mock.sock $T/ff.out $T/page.out $T/mock.out; : > $T/maliit-im.log
$T/mock-server $T/mock.sock > $T/mock.out 2>&1 & MP=$!
python3 $T/listener.py > $T/page.out 2>&1 & LP=$!
rm -rf $T/profile && mkdir -p $T/profile
export XDG_RUNTIME_DIR=/run/user/100000 WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1 MOZ_DISABLE_CONTENT_SANDBOX=1
export GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$T/immodules.cache
export MALIIT_IM_LOG=$T/maliit-im.log
[ "$1" = real ] || export MALIIT_IM_ADDRESS=unix:path=$T/mock.sock
export MOZ_LOG=IMEHandler:5 MOZ_LOG_FILE=$T/ime.log
rm -f $T/ime.log*
[ -n "$WLDBG" ] && export WAYLAND_DEBUG=1
$D/firefox --no-remote --profile $T/profile file://$T/page.html > $T/ff.out 2>&1 & FP=$!
sleep ${SECS:-45}
kill $FP; sleep 2; kill $MP $LP 2>/dev/null
echo "--- page"; cat $T/page.out
echo "--- module log"; cut -c1-170 $T/maliit-im.log
