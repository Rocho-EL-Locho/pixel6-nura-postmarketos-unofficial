# Systemupdate vom Jahreswechsel, vorbereitet am 2026-12-31

Am PC durchgerechnet mit der Paketliste des Handys, **am Handy eingespielt am 2026-12-31 um 20:12**, Ergebnis im Logbuch. Braucht den Nutzer am Handy: ein Neustart mit PIN.

## Was sich ändert

- 225 Pakete aus Alpine und postmarketOS, davon 195 nur neu gebaut. Inhaltlich neu sind vor allem Python 3.14 → 3.15, `libdav1d` 1.6, `iproute2` 7.4 und `ostree`;
  dazu systemd 263-r2 und KWin 6.8.4-r5. Kernel, mesa, NetworkManager, Qt und Firefox bleiben.
- Dazu von uns: `plasma-mobile-back-gesture` 1.0.0-r1, neu gebaut für KWin r5 (#50), und `oriole-plasma` r900 mit den Gesten, dem App-Satz und dem Abgleich (#16, #40).
  Dessen Zusatzpakete (`py3-phonenumbers`, `vdirsyncer` und 38 weitere kleine) gibt es nur noch für Python 3.15, darum ging es nicht vorher.

## Geprüft

- **Rechnung:** `apk upgrade --simulate` mit einer Kopie der Paketdatenbank und den echten Einträgen aus `/etc/apk/world`: geht auf, nichts bleibt hängen, entfernt werden nur
  clang/llvm 21 (dafür 22). Unsere 24 festgenagelten Testpakete bleiben, wie sie sind.
- **Dateien:** alle 269 Pakete liegen auf den Spiegeln, die das Handy benutzt.
- **Python 3.15:** die Testreihen aller elf Dienste-Repos und der Datensicherung bestehen in einem Alpine-Container mit Python 3.15.3.
- **Zurück-Geste:** gegen `kwin-dev` 6.8.4-r5 gebaut, Dateiliste und Abhängigkeiten wie vorher. KWin r4 und r5 sind reine Neubauten wegen `libdisplay-info` 0.4.
- Nicht geprüft: alles, was echte Hardware braucht (Sensoren, Ton, Modem, Start mit Verschlüsselung).

## Ablauf am Handy

Dateien: `stock/testpakete/2026-12-31-systemupdate/` (Baurechner), `neu/` und `rueckweg/` vorher nach `~/kt/systemupdate/`.

1. Akku über 50 %, Kabel dran, `world` sichern: `sudo cp /etc/apk/world /etc/apk/world.vor-update`.
2. **PulseAudio festhalten:** `sudo apk add --simulate postmarketos-base-ui-audio-backend-pulseaudio` (darf nichts ändern), dann ohne `--simulate`.
3. `sudo oriole-upgrade --check` und mit `plan-erwartet.txt` vergleichen. Neuere Fassungen sind in Ordnung; bei Löschungen (außer clang/llvm 21), einem Kernel oder
   PipeWire statt PulseAudio anhalten.
4. `sudo oriole-upgrade --yes`. Es lädt erst alles, sichert die alten Fassungen und schreibt das neue Initramfs in den anderen Slot.
5. In `~/kt/systemupdate/neu`: `sudo apk add --simulate --allow-untrusted ./*.apk` (zwei Aktualisierungen, 40 neue Pakete), dann ohne `--simulate`.
6. `systemctl --failed`, dann Neustart, PIN.
7. `tools/abnahme/abnahme.sh jetzt --ohne ton`, dazu von Hand: Zurück-Geste und Tippen am Rand, WLAN, Mobilfunk, Fingerabdruck, Ton kurz.
8. Gesten und App-Satz: [Schritte](bedienung/2026-12-29-gesten-und-apps.md#prüfung-am-handy).

**Rückweg:** Erst `sudo apk add --allow-untrusted ./*.apk` in `~/kt/systemupdate/rueckweg`, dann `sudo oriole-upgrade --rollback`, `world.vor-update` zurück, Neustart. Startet das neue System
nicht, fällt das Handy nach drei Versuchen auf den alten Slot zurück; die Pakete auf der Platte sind dann aber schon neu.

## Nebenbei gefunden

- **PipeWire wird Vorgabe:** postmarketOS wählt seit dem 2026-12-22 bei Neuinstallationen PipeWire statt PulseAudio und nennt PulseAudio veraltet. Unser Ton (Abstimmung, Anrufe,
  Lautstärke) baut auf PulseAudio. Wer das Pixel 6 jetzt nach unserer Anleitung neu aufsetzt, bekäme die falsche Tonausgabe. Vor der nächsten Veröffentlichung: `oriole-audio` von
  `postmarketos-base-ui-audio-backend-pulseaudio` abhängig machen und in `installieren.md` die Auswahl nennen; auf Dauer den Umstieg planen.
- **mesa:** Alpine hat `libdisplay-info` auf 0.4 gehoben. Unsere Vulkan-Teile (`mesa-vulkan-*` r100) verlangen noch 0.3, wer sie aus unserer Quelle installiert hat, kann nicht
  aktualisieren. Auf dem Handy des Nutzers sind sie nicht installiert. Neubau r101 fertig; der erste Bau nahm `libunwind-dev` aus der
  Bauumgebung mit (Abhängigkeit `libunwind.so.8` statt `libgcc_s.so.1`), nach `apk del libunwind-dev` stimmt er mit r100 überein.
- Der Update-Wächter vergleicht nur Versionsnummern und sieht solche Neubauten nicht.
