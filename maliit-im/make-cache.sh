#!/bin/sh
# Usage: make-cache.sh <install-root>; prints a GTK3 immodules cache.
printf '"%s/sfoslib/gtk-3.0/3.0.0/immodules/im-maliit.so"\n"maliit" "Maliit (Sailfish OS keyboard)" "gtk30" "/usr/share/locale" ""\n\n' "$1"
