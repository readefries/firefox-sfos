#!/bin/sh
# Runs on the phone: dev-glxtest.sh <gfxtest-binary>; probes GL/EGL like Firefox does (Wayland, stdout instead of the pipe).
D=$HOME/ffsfos/firefox
export LD_LIBRARY_PATH=$D/sfoslib:$D XDG_RUNTIME_DIR=/run/user/100000 WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1 GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null MOZ_GFX_DEBUG=1
exec "$1" glx -w
