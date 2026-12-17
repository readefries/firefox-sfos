#!/bin/sh
# Runs on the phone: dev copy with its own profile, Marionette on 2828 and the client side of the Wayland
# protocol logged (xdg_toplevel.set_app_id/set_title, qt_extended_surface properties).
# Usage: windows-cards-run.sh [app-name]  (default ffwc; a Firefox name other than firefox-sfos stays apart from the installed one)
D=$HOME/ffsfos-clipfix/firefox
W=$HOME/ffsfos-clipfix/wc
mkdir -p $W/profile
cat > $W/profile/user.js <<EOF
user_pref("marionette.port", 2828);
user_pref("browser.shell.checkDefaultBrowser", false);
user_pref("browser.startup.homepage_override.mstone", "ignore");
user_pref("startup.homepage_welcome_url", "");
user_pref("datareporting.policy.dataSubmissionEnabled", false);
user_pref("browser.aboutwelcome.enabled", false);
user_pref("extensions.autoDisableScopes", 0);
user_pref("xpinstall.signatures.required", false);
user_pref("extensions.experiments.enabled", true);
EOF
export LD_LIBRARY_PATH=$D/sfoslib:$D
export XDG_RUNTIME_DIR=/run/user/100000
export WAYLAND_DISPLAY=/run/display/wayland-0
export GDK_BACKEND=wayland MOZ_ENABLE_WAYLAND=1 MOZ_DISABLE_CONTENT_SANDBOX=1
export GTK_PATH=$D/sfoslib/gtk-3.0 GDK_PIXBUF_MODULE_FILE=/dev/null
export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export GTK_IM_MODULE=maliit GTK_IM_MODULE_FILE=$D/sfoslib/immodules.cache
export WAYLAND_DEBUG=client MOZ_REMOTE_ALLOW_SYSTEM_ACCESS=1
exec $D/firefox --name "${1:-ffwc}" --no-remote --marionette --profile $W/profile > $W/out.log 2>&1
