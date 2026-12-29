#!/bin/sh
# Selbstrettung für Kaltstart-Tests mit geändertem vendor_boot (z. B. anderer Kernel-Zeile):
# Liegt die Marke /var/lib/kaltstart/marke, wird sie gelöscht; war bis 150 s Boot-Zeit
# (Schlaf zählt mit, Prüfung alle 2 s) nie ein USB-Gadget eingerichtet, schreibt das Skript
# das gesicherte gute vendor_boot zurück
# (/var/lib/kaltstart/vendor_boot-gut.img -> vendor_boot des aktiven Slots), entfernt die Test-Kernel-Zeile und startet hart neu.
# Liegen dort auch boot-gut.img und gut.apk (Kernelpaket), deckt die Rettung einen frisch geflashten Kernel ab:
# boot des aktiven Slots zurückschreiben und das alte Kernelpaket installieren (sonst passen die Module nicht).
# Vorbereitung und Ablauf: logbuch.md 2026-11-23 (HSI0 Schritt 5, Kaltstart).
# Ordner, Pfade und Frist für Trockenproben überschreibbar; Vorgabe wie auf dem Handy.
# aktiver Slot aus der Bootkonfiguration des Bootloaders (seit 2026-12-18 laufen a und b)
# Ohne lesbaren Slot wird nichts geschrieben: /proc/bootconfig war mit r952 leer, die alte Annahme "a" hätte den Rückfall-Slot
# überschrieben. Dann nur Neustart; nach drei gescheiterten Starts nimmt der Bootloader selbst den anderen Slot.
PROC=${KALTSTART_PROC:-/proc}; TEILE=${KALTSTART_TEILE:-/dev/disk/by-partlabel}
SLOT=$(sed -n 's/^androidboot.slot_suffix = "\(_[ab]\)"$/\1/p' $PROC/bootconfig 2>/dev/null)
[ -n "$SLOT" ] || SLOT=$(tr ' ' '\n' < $PROC/cmdline 2>/dev/null | sed -n 's/^androidboot.slot_suffix=\(_[ab]\)$/\1/p' | tail -1)
D=${KALTSTART_D:-/var/lib/kaltstart}; P=$TEILE/vendor_boot$SLOT
neustart() { sync; [ -z "$KALTSTART_TROCKEN" ] || exit 0; echo b > /proc/sysrq-trigger; sleep 5; systemctl reboot --force --force; exit; }
UDC=${KALTSTART_UDC:-/sys/class/udc}
UPTIME=${KALTSTART_UPTIME:-/proc/uptime}
FRIST=${KALTSTART_FRIST:-150}
[ -e $D/marke ] || exit 0
PROBE=$(cat $D/marke 2>/dev/null)
rm -f $D/marke; sync
# Marke mit Inhalt "probe": den Rettungsweg selbst prüfen (Zurückschreiben nach 20 s, auch mit USB)
if [ "$PROBE" = probe ]; then sleep 20; else
# Frist nach Boot-Zeit (CLOCK_BOOTTIME, erstes Feld von /proc/uptime) statt
# „sleep 150“: sleep zählt CLOCK_MONOTONIC und steht im Schlaf still. Ein Test,
# der kurz nach dem Start in deep schlief und danach USB absichtlich trennte,
# löste so 13 min nach dem Start die Rettung aus (2026-12-14). Deshalb alle 2 s
# prüfen: war das Gadget einmal eingerichtet, ist der Start gelungen – Ende.
# Rettung erst, wenn bis Startwert + Frist nie „configured“ zu sehen war.
# Notnagel: ist /proc/uptime nicht lesbar, zählen die Durchläufe (N, wache Zeit).
bootzeit() { t=; { read -r t _ < "$UPTIME"; } 2>/dev/null; echo "${t%%.*}"; }
ENDE=$(($(bootzeit) + FRIST)); N=0
while :; do
	for u in "$UDC"/*/state; do
		[ "$(cat "$u" 2>/dev/null)" = configured ] && { echo "kaltstart-rettung: USB eingerichtet"; exit 0; }
	done
	[ "$(bootzeit)" -ge "$ENDE" ] 2>/dev/null && break
	[ "$N" -ge "$FRIST" ] && break
	sleep 2; N=$((N + 2))
done
fi
if [ -z "$SLOT" ] || [ ! -e "$P" ] || [ ! -s $D/vendor_boot-gut.img ]; then
	echo "kaltstart-rettung: kein USB, aber Slot (${SLOT:-unbekannt}) oder gutes Abbild fehlt – nichts geschrieben, Neustart" >&2
	echo "$(date +%T) RETTUNG: nichts geschrieben, Slot ${SLOT:-unbekannt}" >> ${KALTSTART_LOG:-/var/tmp/kabel-log.txt}
	neustart
fi
echo "kaltstart-rettung: kein USB – schreibe gutes vendor_boot zurück ($SLOT)" >&2
if [ -s $D/boot-gut.img ] && [ -s $D/gut.apk ]; then
	# erst das Paket (schreibt /boot neu), dann die Partitionen aus den gesicherten Abbildern
	${KALTSTART_APK:-apk} add --no-network --allow-untrusted $D/gut.apk 2>&1 | tail -1
	dd if=$D/boot-gut.img of=$TEILE/boot$SLOT bs=1M conv=fsync 2>&1 | tail -1
	cp $D/boot-gut.img ${KALTSTART_BOOT:-/boot}/boot.img
fi
dd if=$D/vendor_boot-gut.img of=$P bs=1M conv=fsync 2>&1 | tail -1
cp $D/vendor_boot-gut.img ${KALTSTART_BOOT:-/boot}/vendor_boot.img
rm -f /etc/kernel-cmdline.d/99-hsi0-test.conf
echo "$(date +%T) RETTUNG: zurückgeschrieben ($(ls $D | tr "\n" " "))" >> ${KALTSTART_LOG:-/var/tmp/kabel-log.txt}
neustart
