#!/bin/sh
# Kabeltest HSI0 Schritt 4: jede Sekunde Zustand, nur bei Änderung eine Zeile
L=/var/tmp/kabel-log.txt; alt=
echo "== start $(date +%T) $(uname -v | cut -d' ' -f1)" >> $L
while :; do
  z="udc=$(cat /sys/class/udc/*/state) ori=$(cat /sys/class/typec/port0/orientation) rolle=$(cat /sys/class/usb_role/*/role) phy=$(cat /sys/bus/platform/devices/11100000.phy/power/runtime_status) vbus=$(cat /sys/class/power_supply/tcpm-source-psy-5-0025/online) schlaf=$(cat /sys/power/suspend_stats/success)"
  [ "$z" = "$alt" ] || { echo "$(date +%T) $z" >> $L; alt=$z; }
  sleep 1
done
