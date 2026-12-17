#!/bin/sh
# export-modem.sh [Stammordner mit vendor.img-Auszug]: Paketquellen von modem-google-oriole zusammenstellen (auf dem x1).
#
# Die Androidteile (cbd, rfsd, bionic …) sind proprietär: nur privat verwenden, nie veröffentlichen.
# Eingabe: Ausgabeordner von tools/modem/umgebung-bauen.sh und die Android-Grundlage aus gnss-google-oriole.
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"; U=${1:-/tmp/modem-umgebung}; P="$R/pmaports/device/testing/modem-google-oriole"
G="$R/pmaports/device/testing/gnss-google-oriole/android-gnss-root.tar.gz"
[ -s "$U/cbd" ] || { echo "erst tools/modem/umgebung-bauen.sh <vendor.img> $U" >&2; exit 1; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$P" "$T/g" "$T/root"; tar -xzf "$G" -C "$T/g"
W=$(dirname "$(find "$T/g" -maxdepth 3 -type d -name apex | head -1)")
cp -a "$W/apex" "$W/system" "$W/vendor" "$T/root/"
cd "$T/root"; rm -rf vendor/bin vendor/etc/gnss vendor/firmware system/bin/servicemanager
mkdir -p vendor/bin vendor/lib64 vendor/firmware system/bin dev proc sys data
for p in efs efs_backup modem_userdata modem_img persist; do mkdir -p mnt/vendor/$p; done
for f in cbd rfsd sh toybox_vendor; do install -m 755 "$U/$f" vendor/bin/$f; done
for f in libjson.so libprop.so; do install -m 644 "$U/$f" vendor/lib64/$f; done
cp -r "$U/carrierconfig" vendor/firmware/; chmod -R u+rwX,go+rX vendor/firmware
ln -sfn vendor/bin bin; ln -sf /vendor/bin/sh system/bin/sh; ln -sf /vendor/bin/tar system/bin/tar
# alle Namen von toybox: fehlt einer, scheitert cbd still am Replay-Archiv, und das Modem findet die SIM nicht
while read -r l; do ln -sf toybox_vendor "vendor/bin/$l"; done < "$R/tools/modem/paket-toybox.txt"
tar --sort=name --mtime='2026-01-01 00:00Z' --owner=0 --group=0 --numeric-owner -cf - -C "$T" root | gzip -n9 > "$P/android-modem-root.tar.gz"
cp "$U/props.vorgabe" "$P/"
for f in oriole-modem oriole-callaudio oriole-ohr oriole-headset gespraech.py ims.py sit.py sms.py esim.py cpctl.py at.py modem-umgebung logdw.py; do cp "$R/tools/modem/$f" "$P/"; done
cp "$R"/tools/modem/paket/* "$P/"
ls -la "$P"
