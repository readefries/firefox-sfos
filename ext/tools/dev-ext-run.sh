#!/bin/sh
# Runs on the phone (use under `flock /tmp/phone.lock`): dev-ext-run.sh <tag> [firefox args]
# Starts the ~/ffsfos dev copy with its own profile ~/ffsfos-ext0108/profile-<tag>, Marionette on 2858, Wayland protocol + widget logging,
# writes the PID to ~/ffsfos-ext0108/<tag>.pid. SFOS_HEADLESS=1 for an off-screen window. Kill by PID when done.
TAG=$1; shift
D=$HOME/ffsfos/firefox; W=$HOME/ffsfos-ext0108
export LD_LIBRARY_PATH=$D/sfoslib:$D XDG_RUNTIME_DIR=/run/user/100000 WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1 MOZ_DISABLE_CONTENT_SANDBOX=1 GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$D/sfoslib/immodules.cache DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1 MOZ_LOG_FILE=$W/$TAG.moz.log MOZ_LOG=${FTLOG:-nsWindow:5}
[ -n "$SFOS_HEADLESS" ] && export MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=1032 MOZ_HEADLESS_HEIGHT=2272
[ -n "$WLDEBUG" ] && export WAYLAND_DEBUG=1
P=$W/profile-$TAG; mkdir -p $P
[ -f $P/user.js ] || echo 'user_pref("marionette.port", 2858);user_pref("browser.shell.checkDefaultBrowser", false);user_pref("browser.aboutwelcome.enabled", false);user_pref("startup.homepage_welcome_url", "about:blank");' > $P/user.js
cd $D; "$D/firefox" --name firefox-sfos --no-remote --profile $P --marionette -purgecaches "$@" >$W/$TAG.out 2>$W/$TAG.err </dev/null &
echo $! > $W/$TAG.pid
