#!/bin/sh
export PATH=/usr/bin:/bin:/usr/sbin:/sbin HOME=/root LANG=de_DE.UTF-8 PYTHONDONTWRITEBYTECODE=1
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t tmpfs tmpfs /run; mount -t tmpfs tmpfs /tmp; mount -t tmpfs tmpfs /root; mkdir -p /run/dbus; dbus-uuidgen --ensure
ip link set lo up 2>/dev/null
python3 /vm/tagmodel.py > /run/model.err 2>&1 &
dbus-daemon --system --fork; sleep 0.5
eval "$(dbus-launch --sh-syntax)"
python3 /vm/mocks.py > /run/mocks.log 2>&1 & sleep 1
/usr/libexec/nfc/neard -n ${NEARD_ARGS} > /run/neard.log 2>&1 & sleep 1
echo On > /run/dpms; export ORIOLE_PANEL=/run/dpms
sh /vm/ablauf.sh 2>&1
echo VM-ENDE; reboot -f
