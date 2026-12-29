#!/bin/sh
# Trockenproben für kaltstart-rettung.sh: schreibt nur in einen eigenen Ordner, startet nie neu
S=$(cd "$(dirname "$0")" && pwd)/kaltstart-rettung.sh; F=0
lauf() { # Name, bootconfig, cmdline, USB-Zustand, Abbilder(ja/nein), erwartet: Inhalt von vendor_boot_a vendor_boot_b
	T=$(mktemp -d); mkdir -p $T/d $T/proc $T/teile $T/udc/x $T/boot
	printf '%s\n' "$2" > $T/proc/bootconfig; printf '%s\n' "$3" > $T/proc/cmdline; echo "$4" > $T/udc/x/state; echo "10.0 1.0" > $T/uptime
	for s in a b; do echo alt > $T/teile/boot_$s; echo alt > $T/teile/vendor_boot_$s; done
	[ "$5" = nein ] || { echo gut > $T/d/vendor_boot-gut.img; echo gut > $T/d/boot-gut.img; echo x > $T/d/gut.apk; }
	touch $T/d/marke
	KALTSTART_D=$T/d KALTSTART_PROC=$T/proc KALTSTART_TEILE=$T/teile KALTSTART_UDC=$T/udc KALTSTART_UPTIME=$T/uptime KALTSTART_FRIST=2 KALTSTART_LOG=$T/log \
		KALTSTART_BOOT=$T/boot KALTSTART_APK=true KALTSTART_TROCKEN=1 sh $S >/dev/null 2>&1
	ist="$(cat $T/teile/vendor_boot_a) $(cat $T/teile/vendor_boot_b) $(cat $T/teile/boot_a) $(cat $T/teile/boot_b)"
	[ "$ist" = "$6" ] && [ ! -e $T/d/marke ] && echo "gut: $1" || { echo "FEHLER: $1: $ist statt $6"; F=1; }
	rm -rf $T
}
B='androidboot.slot_suffix = "_b"'
lauf "USB kommt hoch" "$B" "" configured ja "alt alt alt alt"
lauf "Slot b" "$B" "" default ja "alt gut alt gut"
lauf "Slot a" 'androidboot.slot_suffix = "_a"' "" default ja "gut alt gut alt"
lauf "Slot nur in der Kernel-Zeile" "" "quiet androidboot.slot_suffix=_b x=1" default ja "alt gut alt gut"
lauf "Slot unbekannt: nichts schreiben" "" "quiet" default ja "alt alt alt alt"
lauf "kein gutes Abbild: nichts schreiben" "$B" "" default nein "alt alt alt alt"
exit $F
