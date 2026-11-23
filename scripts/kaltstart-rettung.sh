#!/bin/sh
# Selbstrettung für Kaltstart-Tests mit geändertem vendor_boot (z. B. anderer Kernel-Zeile):
# Liegt die Marke /var/lib/kaltstart/marke, wird sie gelöscht; ist 150 s nach dem Start kein
# USB-Gadget eingerichtet, schreibt das Skript das gesicherte gute vendor_boot zurück
# (/var/lib/kaltstart/vendor_boot-gut.img -> vendor_boot_a), entfernt die Test-Kernel-Zeile und startet hart neu.
# Liegen dort auch boot-gut.img und gut.apk (Kernelpaket), deckt die Rettung einen frisch geflashten Kernel ab:
# boot_a zurückschreiben und das alte Kernelpaket installieren (sonst passen die Module nicht).
# Vorbereitung und Ablauf: logbuch.md 2026-11-23 (HSI0 Schritt 5, Kaltstart).
D=/var/lib/kaltstart; P=/dev/disk/by-partlabel/vendor_boot_a
[ -e $D/marke ] || exit 0
PROBE=$(cat $D/marke 2>/dev/null)
rm -f $D/marke; sync
# Marke mit Inhalt "probe": den Rettungsweg selbst prüfen (Zurückschreiben nach 20 s, auch mit USB)
if [ "$PROBE" = probe ]; then sleep 20; else
sleep 150
for u in /sys/class/udc/*/state; do
	[ "$(cat "$u" 2>/dev/null)" = configured ] && { echo "kaltstart-rettung: USB eingerichtet"; exit 0; }
done
fi
echo "kaltstart-rettung: kein USB – schreibe gutes vendor_boot zurück" >&2
if [ -s $D/boot-gut.img ] && [ -s $D/gut.apk ]; then
	# erst das Paket (schreibt /boot neu), dann die Partitionen aus den gesicherten Abbildern
	apk add --no-network --allow-untrusted $D/gut.apk 2>&1 | tail -1
	dd if=$D/boot-gut.img of=/dev/disk/by-partlabel/boot_a bs=1M conv=fsync 2>&1 | tail -1
	cp $D/boot-gut.img /boot/boot.img
fi
[ -s $D/vendor_boot-gut.img ] && dd if=$D/vendor_boot-gut.img of=$P bs=1M conv=fsync 2>&1 | tail -1
cp $D/vendor_boot-gut.img /boot/vendor_boot.img
rm -f /etc/kernel-cmdline.d/99-hsi0-test.conf
echo "$(date +%T) RETTUNG: zurückgeschrieben ($(ls $D | tr "\n" " "))" >> /var/tmp/kabel-log.txt
sync; echo b > /proc/sysrq-trigger; sleep 5; systemctl reboot --force --force
