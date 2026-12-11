#!/bin/sh
D=$HOME/ffsfos-fenix-home/firefox
export LD_LIBRARY_PATH=$D/sfoslib:$D
export XDG_RUNTIME_DIR=/run/user/100000
export WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1 MOZ_DISABLE_CONTENT_SANDBOX=1 MOZ_LOG_FILE=$HOME/ffsfos-fenix-home/moz.log
export GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$D/sfoslib/immodules.cache
exec $D/firefox --no-remote --profile $HOME/ffsfos-fenix-home/profile "$@"
