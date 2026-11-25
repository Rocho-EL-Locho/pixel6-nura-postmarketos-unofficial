#!/bin/sh
# alltag-kabel.sh "<modi>" [s]: Alltagsweg (Dienst oriole-einschlafen, Display aus, WLAN an) am Kabel mit
# abgeschaltetem Lader, je Modus (deep|s2idle) <s> Sekunden. Misst Strom (Coulomb-Zähler), Zahl und Dauer der
# Schlafphasen, gescheiterte Versuche, Weckgründe. Start als root per systemd-run, danach abmelden (SSH sperrt
# den Schlaf). Das Ende jeder Phase kommt über einen Zeitgeber mit WakeSystem (RTC). Ergebnis: /var/tmp/alltag-kabel.log
L=/var/tmp/alltag-kabel.log; K=/etc/oriole-s2idle.conf; B=/sys/class/power_supply/max170xx_battery
Z=/run/alltag-kabel; D=/run/systemd/sleep.conf.d/99-deep-test.conf; P=/sys/module/exynos_pmu/parameters/gs101_deep
ws() { awk -v n="$1" '$1==n{print $2}' /sys/kernel/debug/wakeup_sources; }
stand() { echo "$(date +%s) $(cat $B/charge_counter) $(cat /sys/power/suspend_stats/success) $(cat /sys/power/suspend_stats/fail) $(ws wlan_oob_irq_wake) $(ws s2mpg10-rtc)"; }
beginn() {	# $1 = Modus, $2 = Rest der Modi, $3 = Sekunden
	if [ "$1" = deep ]; then echo 1 > $P; mkdir -p /run/systemd/sleep.conf.d; printf "[Sleep]\nMemorySleepMode=deep\n" > $D
	else mkdir -p /run/systemd/sleep.conf.d; printf "[Sleep]\nMemorySleepMode=s2idle\n" > $D; fi
	echo "$1|$2|$3|$(stand)" > $Z; date +%s > $Z.zeit
	systemd-run --quiet --on-active=$3 --timer-property=WakeSystem=yes --timer-property=AccuracySec=1s --unit=alltag-ende-$(date +%s) sh /home/user/kt/alltag-kabel.sh ende
}
if [ "$1" = ende ]; then
	IFS='|' read m rest s st0 < $Z; set -- $st0; t0=$1; c0=$2; ok0=$3; f0=$4; w0=$5; r0=$6
	set -- $(stand); t1=$1; c1=$2
	schlaf=$(journalctl -k -o short-unix --since @$t0 --no-pager 2>/dev/null | awk '/PM: suspend entry/{e=$1} /PM: suspend exit/{if(e){s+=$1-e; n++; e=0}} END{printf "%d s in %d Phasen", s, n}')
	{ echo "$(date +%T) $m: $((t1-t0)) s, $(( (c0-c1)/1000 )) mAh, $(awk -v q=$((c0-c1)) -v t=$((t1-t0)) 'BEGIN{printf "%.0f", q*3.6/t}') mA, Schlaf ok +$(($3-ok0)) gescheitert +$(($4-f0)), geschlafen $schlaf, Wecken WLAN +$(($5-w0)) RTC +$(($6-r0)), Akku $(cat $B/capacity) %"
	  journalctl -k --since @$t0 --no-pager 2>/dev/null | grep -oE "WAKEUP_STAT 0x[0-9a-f]+" | sort | uniq -c | tr '\n' ' '; echo
	  journalctl -u oriole-einschlafen --since @$t0 --no-pager -o cat 2>/dev/null | sort | uniq -c | sort -rn | head -5; } >> $L
	if [ -n "$rest" ]; then beginn ${rest%% *} "$(echo $rest | cut -s -d' ' -f2-)" $s; exit 0; fi
	cp /run/alltag-konf $K; rm -f $D $Z; cat /run/alltag-p > $P; python3 /var/tmp/lader.py an >> $L; echo "ende $(date +%T)" >> $L; sync; exit 0
fi
S=${2:-900}; cp $K /run/alltag-konf; cat $P > /run/alltag-p; sed -i 's/^SCHLAF_AM_KABEL=.*/SCHLAF_AM_KABEL=ja/' $K
echo "== $(date '+%F %T') $(uname -v | cut -d' ' -f1) Alltag am Kabel: $1, je $S s" >> $L
python3 /var/tmp/lader.py aus >> $L
grep -q Off /sys/class/drm/card*-DSI-1/dpms || python3 /home/user/kt/power-taste.py >> $L 2>&1
beginn ${1%% *} "$(echo $1 | cut -s -d' ' -f2-)" $S
