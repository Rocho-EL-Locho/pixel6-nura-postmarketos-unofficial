#!/bin/sh
# Kamera K.4 (auf dem Handy als user, braucht /tmp/taste.py): Snapshot mit Umgebung "$@" starten, 6 Fotos per Taste „t“ auslösen,
# prüfen, ob Snapshot noch läuft. Aufruf: snap-test.sh [VAR=wert ...]
export XDG_RUNTIME_DIR=/run/user/$(id -u) DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/$(id -u)/bus WAYLAND_DISPLAY=wayland-0
vorher=$(ls ~/Pictures/Camera | wc -l)
pkill -x snapshot; sleep 2
env "$@" snapshot > /tmp/snap-test.log 2>&1 &
P=$!
sleep 10
echo <PIN> | sudo -S python3 /tmp/taste.py 20 6 4 2>&1 | grep -v sudo | tail -1
sleep 3
if kill -0 $P 2>/dev/null; then z=läuft; else z=ABGESTÜRZT; fi
echo "Variante [$*]: Snapshot $z, Fotos +$(( $(ls ~/Pictures/Camera | wc -l) - vorher ))"
grep -iE "make_current|assert|crit" /tmp/snap-test.log | sort | uniq -c | head -5
