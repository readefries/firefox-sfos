D=$HOME/ffsfos-cover
export XDG_RUNTIME_DIR=/run/user/100000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/100000/dbus/user_bus_socket
export WAYLAND_DISPLAY=/run/display/wayland-0
NAME=$1; shift
python3 $D/wlcover.py --secs 40 "$@" >$D/$NAME.log 2>&1 &
P=$!
sleep 4
(invoker --type=silica-qt5 --no-wait /usr/bin/jolla-clock >/dev/null 2>&1 &)
sleep 6
CLOCK=$(ps -eo pid,args | awk '$2=="/usr/bin/jolla-clock"{print $1}')
kill $CLOCK
sleep 3
sg privileged -c "dbus-send --session --print-reply --dest=org.nemomobile.lipstick /org/nemomobile/lipstick/screenshot org.nemomobile.lipstick.saveScreenshot string:$D/$NAME.png" >/dev/null 2>&1
kill $P
cat $D/$NAME.log
