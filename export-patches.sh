#!/bin/sh
# Regenerate patches/firefox from the working-tree changes of a Firefox checkout, grouped by topic.
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
FX="${1:-$HERE/../firefox}"
O="$HERE/patches/firefox"
git -C "$FX" rev-parse HEAD > "$O/BASE"
d(){ n=$1; shift; git -C "$FX" diff --binary -- "$@" > "$O/$n.patch"; }
d 0001-wayland-wl_seat-compositor-fallbacks widget/gtk/nsWaylandDisplay.cpp widget/gtk/nsWaylandDisplay.h widget/gtk/WaylandSurface.cpp
d 0002-gtk-fullscreen-popup-touch-focus widget/gtk/nsWindow.cpp widget/gtk/nsWindow.h
d 0003-build-sandbox-glxtest-fixes security/sandbox/linux/SandboxFilter.cpp toolkit/xre/gfxtest/glxtest.cpp browser/app/nsBrowserApp.cpp
d 0004-phone-layout-ui browser/app/profile/firefox.js browser/components/customizableui/CustomizableUI.sys.mjs browser/components/tabbrowser/content/tabs.mjs browser/themes/shared/browser-shared.css
d 0005-viewport-and-addons-page dom/base/Document.cpp toolkit/mozapps/extensions/content/aboutaddons.css
