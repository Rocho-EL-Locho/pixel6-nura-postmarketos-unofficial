#!/bin/sh
# deep-gpu.sh: echter deep-Schlaf, danach Kamerazeit; G3D-DVFS-Stufe einmal wechseln; Kamerazeit erneut
L=/var/tmp/deep-gpu.log; K=/home/user/kt
kam() { c=$(su user -c "cam -l 2>/dev/null" | grep -i 109000c0 | cut -d: -f1); a=$(date +%s%N)
  n=$(su user -c "timeout 40 cam -c $c --capture=3 2>&1" | grep -c fps)
  echo "  $1: $n Bilder, $(( ($(date +%s%N) - a)/1000000 )) ms, Seitenfehler neu $(dmesg -c | grep -c 'Unhandled Page fault')" >> $L; sync; }
dv() { insmod $K/dvfsrate.ko $1 2>/dev/null; dmesg | grep dvfsrate | tail -${2:-1} | sed 's/^/  /' >> $L; sync; }
echo "== $(date +%T) $(uname -v | cut -d' ' -f1)" >> $L
dmesg -c > /dev/null; kam vor-deep; dv "" 14
echo 1 > /sys/module/exynos_pmu/parameters/gs101_deep
mkdir -p /run/systemd/sleep.conf.d; printf "[Sleep]\nMemorySleepMode=deep\n" > /run/systemd/sleep.conf.d/99-deep-test.conf
for w in $(seq 1 20); do systemd-inhibit --list --no-pager | grep -q "sshd.*block" || break; sleep 2; done
rtcwake -m no -s 25 >/dev/null 2>&1; systemctl suspend; sleep 12
rm -f /run/systemd/sleep.conf.d/99-deep-test.conf; echo 0 > /sys/module/exynos_pmu/parameters/gs101_deep
dmesg | grep -iE "gs101-sleep" | tail -1 | sed 's/^/  /' >> $L
kam nach-deep-1; kam nach-deep-2; dv "" 14
dv "id=5 khz=302000"; dv "id=5 khz=151000"; kam nach-g3d-wechsel
dv "id=6 khz=${1:-400000}"; dv "id=6 khz=302000"; kam nach-l2-wechsel
echo fertig >> $L; sync
