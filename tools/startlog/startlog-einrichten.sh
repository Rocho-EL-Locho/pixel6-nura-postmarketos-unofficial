#!/bin/sh
# Auf dem Handy als root: startlog-einrichten.sh an   (startlog und startlog.service liegen in /tmp)
#                         startlog-einrichten.sh weg  alles entfernen, Protokolle in /var/lib/startlog bleiben
case $1 in
an)	install -Dm755 /tmp/startlog /usr/local/libexec/startlog && install -m 644 /tmp/startlog.service /etc/systemd/system/startlog.service || exit 1
	# Absturz 20 s stehen lassen (sonst setzt 90-oriole-panic.conf den Wert beim Start zurück): lange Pause = Kernel, kurze = Firmware
	echo 'kernel.panic = 20' > /etc/sysctl.d/90-oriole-panic.conf
	systemctl daemon-reload && systemctl enable startlog.service ;;
weg)	systemctl disable --now startlog.service; rm -f /etc/systemd/system/startlog.service /usr/local/libexec/startlog /etc/sysctl.d/90-oriole-panic.conf
	systemctl daemon-reload; sysctl -q -w kernel.panic=-1 ;;
*)	sed -n 2,3p "$0"; exit 2 ;;
esac
