---
name: oriole-ssh
description: USB-Netzwerk und SSH zum Pixel 6 mit postmarketOS (google-oriole) herstellen und Verbindungsprobleme eingrenzen. Verwenden bei „SSH aufs Handy“, „verbinde dich mit dem Pixel“, „keine Verbindung zum Handy“, „Ping geht nicht“, „USB-Netzwerk“, „telnet Debug-Shell“.
---

# oriole-ssh

Verifiziert am 2026-10-12 (siehe `logbuch.md`).

## WICHTIG – Host-Netz nicht beschädigen
- **NIEMALS `nmcli device connect` auf die Handy-Schnittstelle!** Das hat am 2026-10-12 das Kabel-Profil „Kabelgebundene Verbindung 1“ des Nutzers gekapert und seine Internetverbindung getrennt. Das Profil ist inzwischen fest an `enp16s0` gebunden – trotzdem keine NetworkManager-Profile für das Handy anlegen oder aktivieren.
- Vor jeder anderen Änderung an der Netzwerk-Konfiguration des Rechners: nur lesend prüfen und den Nutzer fragen.

## Adressen
- Handy: `172.16.42.1` (Schnittstelle `usb0`, DHCP-Server läuft dort)
- Rechner: `172.16.42.2/16`
- Benutzer: `user` (SSH-Schlüssel aus `~/.ssh/*.pub` ist installiert; `sudo` braucht das Passwort → `ssh -t`, vom Nutzer ausgeführt)

## Verbindung herstellen (nach jedem Anstecken/Neustart des Handys – sofort, bevor NetworkManager etwas versucht)
Schnittstelle über die USB-ID des pmOS-Gadgets (`18d1:d001`) bestimmen, nicht über den Namen:
```
IFS_FOUND=$(for i in /sys/class/net/*; do [ "$(cat $i/device/../idVendor 2>/dev/null):$(cat $i/device/../idProduct 2>/dev/null)" = "18d1:d001" ] && basename $i; done)
[ "$(echo "$IFS_FOUND" | grep -c .)" = 1 ] || { echo "Abbruch: $(echo "$IFS_FOUND" | grep -c .) Treffer: $IFS_FOUND"; false; } && IF=$IFS_FOUND
nmcli device set "$IF" managed no                    # flüchtig, nur bis zum Abstecken
ip -br addr show "$IF" | grep -q "172.16.42.2/16" || sudo -n ip addr add 172.16.42.2/16 dev "$IF"
ping -c 2 -W 2 172.16.42.1
ssh -o BatchMode=yes user@172.16.42.1 'uname -a; uptime'
```
- Kein oder mehr als ein Treffer → abbrechen und mit `lsusb`/`ip -br link` nachsehen; nie raten (sonst trifft `managed no` womöglich eine fremde Schnittstelle).
- `sudo -n` scheitert ohne gespeicherte sudo-Anmeldung → dann führt der Nutzer aus: `! sudo ip addr add 172.16.42.2/16 dev <if>`
- Optional (nur mit Zustimmung des Nutzers, ändert Host-Konfiguration dauerhaft): NetworkManager-Regel `unmanaged-devices` für das Gadget, damit NM die Schnittstelle nie anfasst.

## Prüfkette bei Problemen
1. `lsusb | grep 18d1` – `4ee0` = Handy im Fastboot; `d001` = pmOS-USB-Gadget läuft. Nichts → Kabel/Handy aus.
   Nach jedem neuen `pmbootstrap install` ändert sich auch der SSH-Host-Key → `ssh-keygen -R 172.16.42.1`.
2. `ip -br link` – neue `enp…`-Schnittstelle? Nein → Initramfs/Gadget kommt nicht hoch (Stufe 2), siehe Skill `oriole-flash` (Debug-Shell).
3. `ip -br addr show $IF` – `172.16.42.2/16` vorhanden? Sonst Schritt „Verbindung herstellen“.
4. `ping 172.16.42.1` – ICMP ist von Virenscanner nicht betroffen.
5. `ssh -v …` – TCP läuft trotz Virenscanner-Proxy. Host-Key geändert (neu installiert) → `ssh-keygen -R 172.16.42.1`.

## Debug-Shell (nur wenn mit pmos.debug-shell gebaut)
Nicht-interaktiv Befehle absetzen:
```
{ sleep 2; echo 'uname -a; cat /proc/cmdline; dmesg | tail -40'; sleep 4; echo exit; } | timeout 20 telnet 172.16.42.1
```

## Virenscanner und adb
- Virenscanner leitet alle TCP-Verbindungen (auch localhost) über seinen Proxy. Für SSH/telnet zum Handy unproblematisch.
- adb (nur unter Android relevant): `export ADB_SERVER_SOCKET=localfilesystem:/tmp/adb-pixel6.sock ANDROID_SERIAL=SERIENNUMMER`
