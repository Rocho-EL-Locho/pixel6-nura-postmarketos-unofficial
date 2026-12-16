#!/bin/sh
# umgebung-bauen.sh <vendor.img> [Zielordner]: alles für /var/lib/modem auf dem Handy zusammenstellen (auf dem x1).
#
# Holt Androids Modemprogramme aus dem Stock-Abbild (dürfen nicht ins Repo), baut libprop.so und legt
# props.vorgabe an (vendor/build.prop plus die wenigen Werte, die sonst init setzt). vendor.img stammt aus
# image-oriole-*.zip der Stock-Firmware (simg2img, lpunpack; braucht debugfs).
#
# Danach auf dem Handy (root), im Ordner mit den Dateien:
#   ./umgebung-einrichten
set -e
V=$1; Z=${2:-/tmp/modem-umgebung}; H=$(cd "$(dirname "$0")" && pwd)
[ -f "$V" ] || { echo "vendor.img fehlt" >&2; exit 1; }
mkdir -p "$Z"
hol() { debugfs -R "dump /$1 $Z/$2" "$V" 2>/dev/null; [ -s "$Z/$2" ] || { echo "$1 nicht im Abbild" >&2; exit 1; }; }
hol bin/cbd cbd; hol bin/rfsd rfsd; hol bin/sh sh; hol bin/toybox_vendor toybox_vendor; hol lib64/libjson.so libjson.so
# Einstellungen je Netzbetreiber, das Modem liest sie über rfsd (tools/modem/sit.py)
debugfs -R "rdump /firmware/carrierconfig $Z" "$V" 2>/dev/null; [ -s "$Z/carrierconfig/cfg.db" ] || { echo "carrierconfig fehlt" >&2; exit 1; }
debugfs -R 'cat /build.prop' "$V" 2>/dev/null | grep -E '^[a-zA-Z][^ ]*=' > "$Z/props.vorgabe"
# persist.vendor.modem.efs.clear.action: ohne „done“ löscht rfsd die EFS-Dateien („FDR case“)
printf '%s\n' ro.boot.slot_suffix=_a ro.bootmode=unknown ro.debuggable=0 vendor.cbd.partition=modem_a \
	persist.vendor.modem.efs.clear.action=done >> "$Z/props.vorgabe"
"$H/bau.sh" "$Z"
cp "$H/modem-umgebung" "$H/logdw.py" "$Z/"
cat > "$Z/umgebung-einrichten" <<'E'
#!/bin/sh
# Auf dem Handy als root: Wurzel der Modem-Umgebung anlegen (Grundlage: die Android-Umgebung aus gnss-google-oriole)
set -e
Q=$(cd "$(dirname "$0")" && pwd); D=/var/lib/modem; R=$D/root
mkdir -p $D; chmod 700 $D
[ -d $R ] || { mkdir $R; cp -a /usr/lib/gnss-oriole/root/apex /usr/lib/gnss-oriole/root/system /usr/lib/gnss-oriole/root/vendor $R/
	rm -rf $R/vendor/bin $R/vendor/etc/gnss $R/vendor/firmware; }	# GPS-Programme braucht hier niemand
mkdir -p $R/dev $R/proc $R/sys $R/vendor/bin $R/vendor/lib64 $R/system/bin $R/data/props
for p in efs efs_backup modem_userdata modem_img persist; do mkdir -p $R/mnt/vendor/$p; done
for p in ssrdump/coredump radio/image log/cbd/err log/rfsd slog gps; do mkdir -p $R/data/vendor/$p; done
for f in cbd rfsd sh toybox_vendor; do install -m 755 $Q/$f $R/vendor/bin/$f; done
for f in libjson.so libprop.so; do install -m 644 $Q/$f $R/vendor/lib64/$f; done
ln -sfn vendor/bin $R/bin; ln -sf /vendor/bin/sh $R/system/bin/sh; ln -sf /vendor/bin/tar $R/system/bin/tar
mkdir -p $R/vendor/firmware; cp -r $Q/carrierconfig $R/vendor/firmware/; chown -R root:root $R/vendor/firmware; chmod -R a+rX $R/vendor/firmware
for l in $(chroot $R /vendor/bin/toybox_vendor); do [ -e $R/vendor/bin/$l ] || ln -s toybox_vendor $R/vendor/bin/$l; done
install -m 755 $Q/modem-umgebung $D/; install -m 644 $Q/logdw.py $Q/props.vorgabe $D/
$D/modem-umgebung kopieren
[ -d $D/vorlage ] || { mkdir $D/vorlage; for p in efs efs_backup modem_userdata modem_a persist; do cp $D/$p.img $D/vorlage/; done; chmod 400 $D/vorlage/*; }
E
chmod 755 "$Z/umgebung-einrichten"; ls -la "$Z"
