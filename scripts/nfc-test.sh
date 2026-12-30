#!/bin/sh
# nfc-test.sh: NFC am Handy prüfen (Kernel ab r956, als root). Ohne Karte läuft alles bis auf die Schritte mit "KARTE".
# nfc-test.sh chip | runden [N] | karte | schlaf   – siehe docs/nfc/2026-12-29-nfc.md
A="org.neard /org/neard/nfc0 org.neard.Adapter"
takt(){ cat /sys/kernel/debug/clk/clkout0/clk_enable_count 2>/dev/null || echo "?"; }      # nur diese eine Datei, nie clk_summary
an(){ busctl set-property $A Powered b "$1"; }
seit=$(date '+%F %T')
fehler(){ journalctl -k --since "$seit" --no-pager | grep -iE 'nfc|nci|clkout|10960000|i2c.*(timeout|error)' | tail -15; }
case "$1" in
chip) uname -r; ls -l /sys/class/nfc/; lsmod | grep -E 'nfc|nci|clkout'; systemctl is-active neard; echo "Takt $(takt) (soll 0)"
  t=$(date +%s%N); an true && echo "eingeschaltet nach $((($(date +%s%N) - t) / 1000000)) ms, Takt $(takt) (soll 1)"; busctl get-property $A Protocols
  an false; echo "aus, Takt $(takt) (soll 0)"; fehler ;;
runden) n=0; g=0; while [ $n -lt "${2:-10}" ]; do n=$((n+1)); an true && busctl call $A StartPollLoop s Initiator && sleep 1 && busctl call $A StopPollLoop && an false && [ "$(takt)" = 0 ] && g=$((g+1)); done
  echo "$g von $n Runden gut"; fehler ;;
karte) an true; busctl call $A StartPollLoop s Initiator; echo "KARTE an die Rückseite halten (20 s) …"; timeout 20 busctl monitor org.neard 2>/dev/null | grep -m6 -E 'Type|URI|Representation|Uid' ; busctl tree org.neard | grep tag; fehler ;;
schlaf) an true; busctl call $A StartPollLoop s Initiator; rtcwake -m no -s 60 >/dev/null; systemctl suspend -i; sleep 5; echo "wach: $(date), Takt $(takt)"
  cat /sys/power/suspend_stats/success; busctl get-property $A Polling; an false; fehler ;;
*) sed -n 2,3p "$0"; exit 1 ;;
esac
