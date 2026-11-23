#!/bin/sh
# Kabeltest HSI0 Schritt 5: dwc3-Kern darf ruhen (power/control=auto), Taschenlampe als Zeichen.
# Dauerlicht = Kabel ziehen bzw. stecken (abwechselnd); 3x Blinken = Handy schläft gleich, Kabel im Schlaf ziehen.
# Am Ende und bei jedem Fehlschlag wieder power/control=on. Protokoll /var/tmp/kabel-log.txt (mit kabel-log.sh).
T="/sys/class/leds/white:torch/brightness"; L=/var/tmp/kabel-log.txt; K=/sys/bus/platform/devices/11110000.usb/power/control
an() { echo 3 > "$T"; }; aus() { echo 0 > "$T"; }
sag() { echo "$(date +%T) SKRIPT $1" >> $L; sync; }
udc() { cat /sys/class/udc/*/state; }
warte() { for w in $(seq 1 $2); do [ "$(udc)" = "$1" ] && return 0; sleep 1; done; return 1; }
ende() { echo on > $K; aus; sag "$1; power/control=on"; exit 0; }
stecken() { sag "$1: Licht an = Kabel stecken"; an
  warte configured 90 && { sag "$1: USB eingerichtet"; aus; return 0; }
  echo on > $K; sag "$1: USB NICHT eingerichtet -> power/control=on"
  warte configured 60 && ende "$1: USB erst mit on" || ende "$1: USB auch mit on nicht" ; }
runde() { sag "$1: Licht an = Kabel ziehen"; an
  warte "not attached" 90 || ende "$1: Kabel wurde nicht gezogen"
  aus; sleep 12; sag "$1: 12 s nach dem Ziehen (erwartet rpm=ssss)"; stecken "$1"; sleep 8; }
sleep ${1:-45}
echo auto > $K; sag "power/control=auto"
runde "Runde 1"
runde "Runde 2 (gedreht)"
sag "Runde 3: 3x Blinken, dann Schlaf 45 s – Kabel im Schlaf ziehen"
for i in 1 2 3; do an; sleep 1; aus; sleep 1; done
for w in $(seq 1 20); do systemd-inhibit --list --no-pager | grep -q "sshd.*block" || break; sleep 2; done
rtcwake -m no -s 45 >/dev/null 2>&1; systemctl suspend; sleep 10
sag "Runde 3: wach, udc=$(udc)"
[ "$(udc)" = configured ] && sag "Runde 3: Kabel war nicht gezogen" || stecken "Runde 3"
ende fertig
