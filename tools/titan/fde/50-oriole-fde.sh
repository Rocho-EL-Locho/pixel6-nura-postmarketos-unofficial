#!/bin/sh
# oriole-fde im Initramfs (hooks-extra, läuft nach mount_subpartitions und vor unlock_root_partition):
# öffnet die Wurzel selbst als /dev/mapper/root – mit PIN (Weaver im Titan M2) und FMP. Danach sieht postmarketOS
# „root“ schon aktiv und ruft weder fde-unlock noch `cryptsetup open` (das unser Format falsch lesen würde).
# Ohne oriole-Container (Subsystem oriole-inline) tut der Hook nichts.
log() { echo "oriole-fde: $*"; echo "oriole-fde: $*" > /dev/kmsg 2>/dev/null; }

[ -e /dev/mapper/root ] && exit 0
dev=
for d in $(blkid -t TYPE=crypto_LUKS -o device 2>/dev/null); do
	oriole-fde status "$d" >/dev/null 2>&1 && { dev=$d; break; }
done
[ -n "$dev" ] || exit 0
log "Container $dev"

# Titan M2 (/dev/gsc0) und Anzeige/Touch für die PIN-Eingabe
modprobe -a gsa_aoc gs101_drm 2>/dev/null
i=0
while [ ! -e /dev/gsc0 ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i + 1)); done
[ -e /dev/gsc0 ] || log "/dev/gsc0 fehlt – nur das Notfall-Passwort geht"

plymouth --ping 2>/dev/null && plymouth hide-splash
n=0
while [ ! -e /dev/mapper/root ]; do
	# Testschlüssel nur in RAM-Abbildern (scripts/ram-boot.sh), nie im geflashten Initramfs
	if [ -r /oriole-fde-test.key ] && [ $n -eq 0 ]; then
		oriole-fde open "$dev" root --keyfile /oriole-fde-test.key </dev/null && break
		log "Testschlüssel passt nicht"
	fi
	CRYPTTAB_SOURCE="$dev" CRYPTTAB_TRIED="$n" unl0kr | oriole-fde open "$dev" root
	rc=$?
	n=$((n + 1))
	[ "$rc" = 3 ] && sleep 5
done
log "Wurzel offen"
exit 0
