#!/bin/sh
# GPS G.2 Test (Pixel 6, lokal): Broadcom-Kette in der bionic-Chroot starten,
# NMEA der gnss-bridge nach /tmp/gnss-nmea.log, Meldungen nach /tmp/gnss-*.log.
# Aufruf als root: gnss-test.sh [sekunden] ["breite länge genauigkeit-m"]
# (Näherungsposition für inject_location, z. B. aus where-am-i/WLAN-Ortung)
DAUER=${1:-60}
POS=${2:-}
R=/opt/android-gnss
mountpoint -q /sys/fs/selinux || mount -t selinuxfs selinuxfs /sys/fs/selinux
[ "$(cat /sys/fs/selinux/deny_unknown)" = 0 ] || cat /opt/gnss-selinux/dummy.pol > /sys/fs/selinux/load
# Android-Log (liblog → /dev/socket/logdw) mitschreiben
python3 /opt/logdw-empfaenger.py /dev/socket/logdw /run/gnss-share.sock > /tmp/gnss-logcat.log 2>&1 &
LOGPID=$!
sleep 1
unshare -m sh -s "$R" "$DAUER" "$POS" <<'IN'
R=$1; DAUER=$2; POS=$3
mount --bind /dev "$R/dev" && mount -t proc proc "$R/proc" && mount --bind /sys "$R/sys" &&
	mount -t selinuxfs selinuxfs "$R/sys/fs/selinux" || exit 9
mkdir -p "$R/data/vendor/gps"
chroot "$R" /vendor/bin/vndservicemanager /dev/vndbinder > /tmp/gnss-vndsm.log 2>&1 &
sleep 1
chroot "$R" /vendor/bin/fake-sensorservice > /tmp/gnss-fakesensor.log 2>&1 &
# NMEA-Ausgabe von gpsd (gps.xml NmeaOutName) als FIFO, Leser auf der Linux-Seite
rm -f "$R/data/vendor/gps/nmea_out"; mkfifo -m 666 "$R/data/vendor/gps/nmea_out"
cat "$R/data/vendor/gps/nmea_out" > /tmp/gnss-nmea-out.log 2>/dev/null &
chroot "$R" /vendor/bin/hw/lhd /vendor/etc/gnss/lhd.conf > /tmp/gnss-lhd.log 2>&1 &
sleep 12
chroot "$R" /vendor/bin/preload-exec /vendor/lib64/libgnss-shim.so /vendor/bin/hw/gpsd -c /vendor/etc/gnss/gps.xml > /tmp/gnss-gpsd.log 2>&1 &
sleep 3
timeout -s INT "$DAUER" chroot "$R" /vendor/bin/gnss-bridge /data/vendor/gps/nmea.sock 1000 $POS > /tmp/gnss-nmea.log 2> /tmp/gnss-bridge.log
echo "bridge-rc=$?"
IN
for p in gnss-bridge gpsd lhd fake-sensorserv vndservicemanag; do pkill -x "$p"; done
pkill -f "[c]at /opt/android-gnss/data"
sleep 1
kill $LOGPID 2>/dev/null
echo "NMEA-Zeilen: Brücke $(wc -l < /tmp/gnss-nmea.log), nmea_out $(wc -l < /tmp/gnss-nmea-out.log)"
