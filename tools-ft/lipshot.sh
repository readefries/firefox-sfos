#!/bin/sh
# lipshot.sh out.png [scale-divisor]: screenshot of the whole phone screen through lipstick (needs the privileged group, hence sg).
set -e
H=${HOST:-sailfish.usb}
ssh $H "rm -f lipshot.png"; ssh $H 'export DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/dbus/user_bus_socket; sg privileged -c "gdbus call --session --dest org.nemomobile.lipstick --object-path /org/nemomobile/lipstick/screenshot --method org.nemomobile.lipstick.saveScreenshot /home/defaultuser/lipshot.png" >/dev/null; true'
scp -q $H:lipshot.png "$1"
