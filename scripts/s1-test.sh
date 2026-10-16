#!/bin/sh
# s1-test.sh – Pixel 6 (S.1): Suspend-Tests als root, Ergebnisse nach /var/tmp/s1-test.log
# Aufruf: s1-test.sh pmtest <stufe>      (freezer|devices|platform, state=freeze)
#         s1-test.sh zyklen <anzahl> <s> [wach-s] (rtcwake -m freeze, danach wach-s wach, Standard 8)
L=/var/tmp/s1-test.log
zustand() {
	echo "  WLAN: $(nmcli -t -f DEVICE,STATE dev 2>/dev/null | grep ^wlan0: | cut -d: -f2)" \
	     "Display: $(cat /sys/class/drm/card*-DSI-1/dpms)" \
	     "Module: $(lsmod | grep -c -E '^(bcmdhd4389|pcie_gs101|hci_uart|bcm47765) ')" \
	     "decon-timeouts: $(grep timeouts /sys/kernel/debug/gs101-drm/decon 2>/dev/null | awk '{print $2}')" >> $L
}
case "$1" in
pmtest)
	echo "$(date +%T) pm_test=$2 START" >> $L; zustand; sync; sleep 1
	echo "$2" > /sys/power/pm_test
	echo freeze > /sys/power/state; rc=$?
	echo none > /sys/power/pm_test
	echo "$(date +%T) pm_test=$2 ENDE rc=$rc" >> $L; sleep 5; zustand; sync ;;
zyklen)
	i=1
	while [ $i -le "$2" ]; do
		echo "$(date +%T) Zyklus $i START" >> $L; zustand; sync
		rtcwake -m freeze -s "$3" >/dev/null 2>&1; rc=$?
		echo "$(date +%T) Zyklus $i ENDE rc=$rc Weckgrund: $(cat /sys/power/pm_wakeup_irq 2>/dev/null)" >> $L
		sleep "${4:-8}"; zustand; sync
		i=$((i + 1))
	done ;;
esac
