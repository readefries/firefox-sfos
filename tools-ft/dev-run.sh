#!/bin/sh
# Dev launcher for the copy deploy.sh puts in ~/ffsfos (mirrors rpm/launcher.c, including the
# -purgecaches stamp, so a stale startupCache cannot survive a redeploy). Extra arguments go to Firefox.
# Env: SFOS_PROFILE (default $D/profile), SFOS_HEADLESS=1 (1032x2272, for tests).
D="$(cd "$(dirname "$0")" && pwd)"
F=$D/firefox
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"
export LD_LIBRARY_PATH=$F/sfoslib:$F
export WAYLAND_DISPLAY="${WAYLAND_DISPLAY:-/run/display/wayland-0}"
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1
export GTK_PATH=$F/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$F/sfoslib/immodules.cache
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=$XDG_RUNTIME_DIR/dbus/user_bus_socket}"
if [ -n "$SFOS_HEADLESS" ]; then
  export MOZ_HEADLESS=1 MOZ_HEADLESS_WIDTH=1032 MOZ_HEADLESS_HEIGHT=2272 MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1
fi
PROFILE="${SFOS_PROFILE:-$D/profile}"
mkdir -p "$PROFILE"
want=$(stat -c %Y.%s "$F/omni.ja" "$F/browser/omni.ja" | tr '\n' .)
have=$(cat "$PROFILE/omni-stamp" 2>/dev/null)
PURGE=
if [ "$want" != "$have" ]; then
  PURGE=-purgecaches
  echo "$want" > "$PROFILE/omni-stamp"
fi
cd "$D"
exec "$F/firefox" --name firefox-sfos --profile "$PROFILE" $PURGE "$@"
