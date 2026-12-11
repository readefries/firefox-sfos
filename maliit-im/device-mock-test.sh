#!/bin/sh
# Runs on the device: mock maliit-server + test-entry using the mock via MALIIT_IM_ADDRESS.
T=$HOME/ffsfos/test
D=$HOME/ffsfos/firefox
export LD_LIBRARY_PATH=$D/sfoslib:$D
rm -f $T/mock.sock
$T/mock-server $T/mock.sock > $T/mock.out 2>&1 &
MP=$!
sleep 1
$T/device-test.sh 16 manual MALIIT_IM_ADDRESS=unix:path=$T/mock.sock 2>&1 | grep -E 'TEXT|COMMIT|PREEDIT|DELETE|KEY|RESET|MANUAL'
kill $MP
echo "--- module log"; cat $T/maliit-im.log | cut -c1-200
echo "--- mock"; cat $T/mock.out | cut -c1-160
