#!/bin/sh
# on phone: ~/ffsfos-input/run.sh  (starts listener + firefox with real maliit-server, logs)
T=$HOME/ffsfos-input
D=$T/firefox
export LD_LIBRARY_PATH=$D/sfoslib:$D
rm -rf $T/profile; mkdir -p $T/profile
cp $T/user.js $T/profile/user.js
python3 $T/listener.py > $T/page.out 2>&1 & echo $! > $T/listener.pid
export XDG_RUNTIME_DIR=/run/user/100000 WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1 MOZ_DISABLE_CONTENT_SANDBOX=1
export GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$D/sfoslib/immodules.cache
export MALIIT_IM_LOG=$T/maliit-im.log
export MOZ_LOG=IMEHandler:5 MOZ_LOG_FILE=$T/ime.log
rm -f $T/ime.log* $T/maliit-im.log $T/ff.out
$D/firefox --no-remote --profile $T/profile file://$T/page.html > $T/ff.out 2>&1 &
echo $! > $T/ff.pid
