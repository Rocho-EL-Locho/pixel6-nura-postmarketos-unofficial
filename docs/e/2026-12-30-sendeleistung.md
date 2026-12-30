# Weniger Sendeleistung am Körper

Stand 2026-12-30, **nur am PC geprüft**. Dienst `oriole-tx-power` (`oriole-system`, Zweig `tx-power`), Bewegungsmelder in `oriole-sensors` (Zweig `motion`).

## Warum

Die Zulassung eines Handys (SAR-Grenzwerte) setzt voraus, dass es in der Hand, in der Tasche und am Ohr schwächer sendet. Android meldet WLAN, Bluetooth und Modem dafür
laufend, wie das Handy benutzt wird. Bei uns meldete niemand etwas; die Chips kennen nur die Grenzen des Landes. Ob unser WLAN dadurch wirklich stärker sendet, ist sehr
wahrscheinlich, aber erst sicher, wenn `sar_enable` am Handy gelesen ist (Schritt 1 unten).

## Was Android macht (Werksabbild, per REA)

| Empfänger | Regel |
|---|---|
| WLAN | Eine Nummer für die Lage: am Ohr, in Bewegung, Hotspot, jeweils mit und ohne Mobilfunk und Bluetooth-Musik. Der Treiber macht daraus die Stufe der Firmware. Volle Leistung nur, wenn das Handy still liegt, nicht am Ohr ist und keinen Hotspot betreibt. |
| Bluetooth | Obergrenzen je Antenne und Übertragungsart aus einer Tabelle für Modell und Region, HCI-Herstellerbefehl 0xFE69. |
| Modem | Der ganze Zustand als protobuf-Nachricht auf `/dev/oem_ipc0`. Das Modem entscheidet selbst. |

„Still“ heißt: Der Beschleunigungssensor zeigt eine Weile nicht einmal das Zittern einer Hand. Danach wacht nur noch der Bewegungsmelder des Sensorchips; die erste
Berührung zählt sofort als Bewegung.

## Umsetzung

- **`oriole-sensors`:** Schnittstelle `org.oriole.Motion` (`Moving`). Der AoC sammelt die Messwerte und gibt sie einmal je Sekunde ab; nach 20 s Ruhe läuft nur noch sein
  Bewegungsmelder, und Linux hört nichts mehr, bis jemand das Handy anfasst.
- **`oriole-tx-power`:** kennt Gespräch und Hörer (`oriole-modem`), Hotspot, WLAN und mobile Daten (NetworkManager), Bluetooth-Musik (BlueZ) und die Bewegung. Im Zweifel gilt
  das Handy als gehalten: ohne Sensordienst, nach dem Start und nach dem Aufwachen.
- **Schlaf:** Vor dem Einschlafen setzt der Dienst die Stufe für den Körper, logind wartet so lange. Bewusste Abweichung: Unter Android wacht der Sensorchip im Schlaf weiter,
  bei uns bleibt es im Schlaf bei der schwächeren Stufe. Der Sensor läuft erst wieder, wenn das Handy 10 s wach ist.
- **WLAN-Neustart:** Der Treiber vergisst die Stufe, wenn der Chip neu startet. Der Dienst setzt sie bei jeder Änderung, die NetworkManager meldet, erneut.
- **Modem:** eingebaut, aber aus (`MODEM=off`), bis es am Handy geprüft ist. Der Kanal ist nur für Frage und Antwort offen; ein dauernd offener bekäme auch Anfragen des
  Modems, und unbeantwortete wecken das Handy alle 10 s (so auf `/dev/oem_ipc1` gesehen).
- **Tabellen:** `sarconfig.info` (WLAN) und `bluetooth_power_limits*.csv` gehören Google und liegen in den privaten Paketen `firmware-google-oriole-wlan` r1 und `-bt` r2;
  bauen mit `oriole-android-parts` (Zweig `tx-power`). Ohne sie nimmt WLAN die fünf Lagen, die der Treiber selbst kennt, und Bluetooth bleibt wie bisher.

## Geprüft

- Die WLAN-Regel für alle 128 Kombinationen gegen eine zweite, wörtlich nach Androids Vergleichsreihenfolge geschriebene Fassung.
- Der ganze Dienst am echten D-Bus mit nachgebildeten Nachbarn; zwölf eingebaute Fehler werden alle gefunden.
- Die Befehle an die Chips mit einem echten Kernel in einer virtuellen Maschine (`tests/radio-vm`): Der Kernel nimmt die Form des WLAN-Befehls an, der Bluetooth-Befehl kommt
  bei einem nachgebildeten Chip genau so an.
- Die Nachricht ans Modem für 2002 Zustände Byte für Byte gegen Googles `libsit_oem.so` unter qemu.

Die Belastung selbst können wir nicht messen, nur unsere Befehle mit Androids vergleichen.

## Prüfung am Handy

1. **Vor dem Einspielen** nachsehen, wie es bisher war: `oriole-tx-power` aus dem Paket kopieren und als root `oriole-tx-power status` aufrufen. `sar_enable = 0` heißt: bisher
   ohne Abschlag gesendet.
2. Pakete einspielen, `sudo systemctl start oriole-tx-power`, `sudo oriole-tx-power status`: in der Hand „body“, Stufe im Chip größer 0.
3. Handy 30 s still auf den Tisch, `ssh` von einem Rechner aus: „full“, `sar_enable = 0`. Anfassen: sofort wieder „body“.
4. `journalctl -u oriole-tx-power`: Bluetooth meldet „caps … dBm“ und die Tabelle für EU. Steht dort die allgemeine Tabelle, nennt der WLAN-Treiber kein Land; dann `REGION=EU`.
5. Bluetooth-Kopfhörer, Hotspot und WLAN aus/an je einmal: Die Zeile wechselt, die Verbindung bleibt.
6. Anruf (nur mit Zustimmung): am Ohr „head, mobile radio“, mit Lautsprecher „body, mobile radio“.
7. Schlaf: Handy eine Stunde liegen lassen, Schlafstrom wie vorher; Push über WLAN kommt an.
8. Reichweite: Am Rand des WLAN bricht die Verbindung nicht früher ab als beim Pixel 10.
9. Modem: SAR-Zustand lesen (`sit.py ask raw 0x4100`, dafür den Dienst `oriole-modem` kurz anhalten), `MODEM=on`, Dienst neu starten, Journal zeigt „Modem: …“ ohne „no answer“,
   erneut lesen. Danach eine Stunde Schlaf mit mobilen Daten: Das Modem darf das Handy nicht alle 10 s wecken (`scripts/lte-ruhe.sh`).

Rückweg: `sudo systemctl disable --now oriole-tx-power`; einzeln `WIFI=off`, `BLUETOOTH=off`, `MODEM=off` in `/etc/oriole-tx-power.conf`.
