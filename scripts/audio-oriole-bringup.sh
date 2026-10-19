#!/bin/sh
# AoC-Audio + CS35L41-Lautsprecher-DSP (Klang-Tiefe) hochfahren.
# Nur wirksam unter dem E.2-Kernel (AoC-Audio); unter dem geflashten r82 passiert nichts.
# Idempotent: ist die Soundkarte schon da, wird NUR das Mixer-Routing gesetzt
# (kein erneutes AoC-Firmware-Laden -> kein Reset der laufenden Kette).
#
# Lautsprecher-Tiefe: lädt Googles CSPL-Schutz-/Tuning-Firmware in den CS35L41-DSP
# (L/R DSP1 Preload) und fährt die lauteste KRATZFREIE Analog-Verstärkung (12/20).
# Höher (13) übersteuert, solange keine CS35L41-Kalibrierung eingespielt ist.
set -u
AOC=/sys/devices/platform/19000000.aoc

if [ ! -e /proc/asound/card0/id ]; then
	# Module (nicht alle werden automatisch geladen)
	for m in trusty-core trusty-log trusty-virtio trusty-ipc gsa_aoc mailbox_wc \
	         aoc_core aoc_alsa_dev; do
		modprobe "$m" 2>/dev/null || true
	done
	# AoC-Firmware laden -> "did become online with N services"
	[ -e "$AOC/firmware" ] && echo aoc.bin > "$AOC/firmware" 2>/dev/null || true
	# auf Soundkarte warten (max ~15 s)
	i=0
	while [ ! -e /proc/asound/card0/id ] && [ "$i" -lt 30 ]; do
		sleep 0.5; i=$((i + 1))
	done
fi

if [ ! -e /proc/asound/card0/id ]; then
	echo "audio-oriole-bringup: AoC-Soundkarte nicht erschienen (laeuft der E.2-Kernel?)" >&2
	exit 1
fi

set_c() { amixer -c0 cset name="$1" "$2" >/dev/null 2>&1; }

# Datenpfad AoC -> CS35L41 (TDM_0) und DSP-Eingang auf ASPRX1
set_c 'TDM_0_RX Mixer EP1'  1
set_c 'L DSP RX1 Source'    1
set_c 'R DSP RX1 Source'    1

# Lautsprecher-DSP: Firmware-Variante "Protection" (9) und Preload an -> CSPL laedt
set_c 'L DSP1 Firmware'     9
set_c 'R DSP1 Firmware'     9
set_c 'L DSP1 Preload Switch' 1
set_c 'R DSP1 Preload Switch' 1

# Lauteste kratzfreie Verstaerkung (ohne Kalibrierung): 12/20
set_c 'L Analog PCM Volume' 12
set_c 'R Analog PCM Volume' 12

echo "audio-oriole-bringup: AoC-Audio + Lautsprecher-DSP aktiv (Verstaerkung 12)."
