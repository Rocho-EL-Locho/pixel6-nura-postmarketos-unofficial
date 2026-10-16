# Offene Tests – Pixel 6 (postmarketOS)

Stand 2026-10-16. Erledigte Punkte abhaken (`[x]`) und das Ergebnis mit Datum dahinterschreiben; Geräteversuche zusätzlich ins `logbuch.md`.
Befehle auf dem Handy: per SSH (`ssh user@172.16.42.1`) oder im Phosh-Terminal; `sudo` fragt die Geräte-PIN.

## GPS (G.3 / G.3b)

- [ ] **Draußen-Test** – freier Himmel, WLAN aus, Kabel ab.
  1. Karten-App öffnen, Zeit bis zur Position stoppen.
  2. App schließen, ~1 min warten.
  - Erwartet: Position nach ≲ 30 s mit kleinem Genauigkeitskreis; danach läuft nichts mehr (`systemctl is-active gnss-oriole.service` → `inactive`).
- [ ] **Zeitvergleich mit/ohne SUPL** – bei gutem Empfang (draußen), WLAN **an**, Handy liegt still.
  1. Je Lauf vorher `sudo rm /var/lib/gnss-oriole/letzte-position` (Kaltstart mit nur LTO bzw. SUPL).
  2. Mit SUPL: `sudo python3 /var/tmp/gnss-zaehl.py 180` → „erster Fix nach … s“ notieren.
  3. Ohne SUPL: `sudo mkdir -p /run/systemd/system/gnss-oriole.service.d && printf '[Service]\nEnvironment=GNSS_SUPL=aus\n' | sudo tee /run/systemd/system/gnss-oriole.service.d/supl.conf && sudo systemctl daemon-reload`, dann wie 2.; danach `sudo rm -r /run/systemd/system/gnss-oriole.service.d && sudo systemctl daemon-reload`.
  4. 2–3 Runden abwechselnd (Empfang schwankt mit der Zeit).
  - Erwartet: mit SUPL schnellerer erster Fix. (`gnss-zaehl.py` liegt in `scripts/`, nach einem Neustart neu nach `/var/tmp/` kopieren.)
- [ ] **GeoClue-Hänger beim Start** – bei Gelegenheit beobachten: Karten-App findet keine Position und `systemctl status geoclue` steht auf „activating“. Dann sofort Backtrace ziehen: `sudo gdb -q -p $(systemctl show -p MainPID --value geoclue) -batch -ex "thread apply all bt" > /var/tmp/geoclue-bt.txt` (gdb ist installiert). Bisher 2× am 2026-10-15, nicht reproduzierbar.

## WLAN (C.2, Task 7 aus dem Plan)

- [ ] **Aus/An über Phosh** – WLAN im Schnellmenü 5× aus- und einschalten. Erwartet: verbindet jedes Mal wieder mit dem bekannten Netz, `dmesg` ohne Oops.
- [ ] **Treiber entladen/laden** – `sudo modprobe -r bcmdhd4389 && sudo modprobe bcmdhd4389`. Erwartet: `wlan0` kommt wieder, verbindet sich.
- [ ] **WPA3 und 802.1X** – mit einem WPA3-Netz bzw. einem Firmen-/Eduroam-Netz (802.1X) verbinden. Erwartet: Verbindung kommt zustande.
- [ ] **Strom** – Display aus, Kabel ab, 10 min mit verbundenem WLAN im Leerlauf vs. WLAN aus (Skript wie `scripts/gnss-strom.sh`, Phasen anpassen). Erwartet: Mehrverbrauch notieren.
- [ ] **Rückschritte** – nach WLAN-Last: Display an/aus, Bluetooth, GPS funktionieren weiter.

## Bluetooth (C.3)

- [ ] **A2DP** – Kopfhörer/Lautsprecher koppeln, Musik abspielen. Erwartet: Ton ohne Aussetzer.
- [ ] **HID** – Bluetooth-Tastatur oder -Maus koppeln. Erwartet: Eingaben kommen an.
- [ ] **BLE** – z. B. `bluetoothctl scan le` bzw. eine BLE-Uhr/-Sensor. Erwartet: Geräte werden gefunden/verbinden.
- [ ] **Strom** – Display aus, Kabel ab: Bluetooth an (ungekoppelt) vs. `bluetoothctl power off`. Bekannt: `power off` lässt BT_REG_ON an – Mehrverbrauch notieren.
