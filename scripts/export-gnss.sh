#!/bin/bash
# export-gnss.sh – Pixel 6 (lokal, G.3): füllt das private pmaports-Paket
# gnss-google-oriole. Läuft auf dem Baurechner (NDK r27c unter quellen/werkzeuge/).
#  1. Chroot-Abzug vom Handy (einmalig) nach stock/gnss-root.tar – ohne data/, *.alt,
#     *.orig und ohne eigene Programme (die werden hier neu gebaut)
#  2. NDK-Programme bauen, Konfigurationen erzeugen, Tarball deterministisch packen
#  3. Paketdateien kopieren, pmbootstrap checksum
# Umgebung: HANDY (Standard user@172.16.42.1)
set -euo pipefail
R=$(cd "$(dirname "$0")/.." && pwd)
T=$R/tools/gnss-oriole
P=$R/pmaports/device/testing/gnss-google-oriole
CC=$R/quellen/werkzeuge/android-ndk-r27c/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang
HANDY=${HANDY:-user@172.16.42.1}
ABZUG=$R/stock/gnss-root.tar
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT

if [ ! -f "$ABZUG" ]; then
	echo "Chroot-Abzug vom Handy → $ABZUG"
	ssh "$HANDY" 'cd /opt/android-gnss && tar -cf - --exclude=./data --exclude="*.alt" --exclude="*.orig" \
		--exclude=./vendor/bin/gnss-bridge --exclude=./vendor/bin/fake-sensorservice \
		--exclude=./vendor/bin/preload-exec --exclude=./vendor/lib64/libgnss-shim.so .' > "$ABZUG.neu"
	scp -q "$HANDY":/opt/gnss-selinux/dummy.pol "$R/stock/gnss-dummy.pol"
	mv "$ABZUG.neu" "$ABZUG"
fi

mkdir -p "$W/root"
tar -xf "$ABZUG" -C "$W/root"
mkdir -p "$W/root/data/vendor/gps" "$W/root/dev" "$W/root/proc" "$W/root/sys"
"$CC" -O2 -Wall -o "$W/root/vendor/bin/gnss-bridge" "$R/tools/gnss-bridge/gnss-bridge.c"
"$CC" -O2 -Wall -o "$W/root/vendor/bin/fake-sensorservice" "$R/tools/gnss-bridge/fake-sensorservice.c"
"$CC" -O2 -Wall -o "$W/root/vendor/bin/preload-exec" "$R/tools/gnss-bridge/preload-exec.c"
"$CC" -O2 -Wall -shared -fPIC -o "$W/root/vendor/lib64/libgnss-shim.so" "$R/tools/gnss-bridge/gnss-shim.c"

# SUPL (G.3b): scd aus dem Stock-Vendor-Abbild, eigene scd.conf, Platzhalter für
# die Bind-Mounts der Kette (hosts, supl-ca.pem)
VENDOR=$R/stock/vendor-extrakt/vendor.img
debugfs -R "dump /bin/hw/scd $W/root/vendor/bin/hw/scd" "$VENDOR" 2>/dev/null
[ -s "$W/root/vendor/bin/hw/scd" ] || { echo "scd nicht aus $VENDOR geholt" >&2; exit 1; }
chmod 755 "$W/root/vendor/bin/hw/scd"
printf 'LogEnabled=true\nLog=LOGCAT\nLogDirectory=/data/vendor/gps/log/\nNvStorageDir=/data/vendor/gps/\nTcpConnectionTimeout=20\n' \
	> "$W/root/vendor/etc/gnss/scd.conf"
: > "$W/root/system/etc/hosts"
: > "$W/root/vendor/etc/gnss/supl-ca.pem"

G=$W/root/vendor/etc/gnss
# Normalbetrieb: NMEA über das Android-Log (LOGCAT), nur Warnungen
grep -q 'Log="LOGCAT"' "$G/gps.xml" && grep -q 'LogFacMask="LOG_NMEA"' "$G/gps.xml" &&
	grep -q 'IgnoreInjectedSystemTime="false"' "$G/gps.xml" && grep -q 'SensorsMask="0x0"' "$G/gps.xml" ||
	{ echo "gps.xml im Abzug ist nicht im NMEA-Normalbetrieb" >&2; exit 1; }
sed -i -e 's#SuplTlsCertPath="/vendor/etc/gnss/gps.cer"#SuplTlsCertPath="/vendor/etc/gnss/supl-ca.pem"#' "$G/gps.xml"
grep -q 'SuplTlsCertPath="/vendor/etc/gnss/supl-ca.pem"' "$G/gps.xml" || { echo "gps.xml: SuplTlsCertPath nicht gesetzt" >&2; exit 1; }
sed -e 's/LogPriMask="LOG_WARNING"/LogPriMask="LOG_DEBUG"/' \
	-e 's/LogFacMask="LOG_NMEA"/LogFacMask="LOG_DEFAULT_FULL"/' "$G/gps.xml" > "$G/gps-diagnose.xml"
# lhd: Log ins Android-Log statt Datei – der Empfänger braucht „OnLhReady“ als Bereit-Meldung
sed -i -e 's/^Log=FILE/Log=LOGCAT/' "$G/lhd.conf"
grep -q '^LogEnabled=true' "$G/lhd.conf" && grep -q '^Log=LOGCAT' "$G/lhd.conf" ||
	{ echo "lhd.conf: Log nicht auf LOGCAT" >&2; exit 1; }

mkdir -p "$P"
tar --sort=name --mtime=@0 --owner=0 --group=0 --numeric-owner --format=gnu -C "$W" -cf - root |
	gzip -n -9 > "$P/android-gnss-root.tar.gz"
cp "$R/stock/gnss-dummy.pol" "$P/dummy.pol"
cp "$T/logdw_empfaenger.py" "$T/gnss-oriole-start" "$T/gnss-oriole-kette" "$T/gnss-oriole-lto" \
	"$T/gnss-oriole.socket" "$T/gnss-oriole.service" "$T/gnss-oriole-lto.service" "$T/gnss-oriole-lto.timer" \
	"$T/90-oriole-gnss.conf" "$T/gnss-oriole.tmpfiles" "$P/"
# APKBUILD aus der Vorlage, sha512sums aus dem bestehenden Paket behalten pmbootstrap checksum vor
cp "$T/APKBUILD" "$P/APKBUILD"
ls -la "$P"
echo "Weiter: pmbootstrap checksum gnss-google-oriole && pmbootstrap build --lax gnss-google-oriole"
