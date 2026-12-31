# Offene Tests – Pixel 6 (postmarketOS)

Stand 2026-12-19 (Überblick: [README](../README.md)). Erledigtes abhaken (`[x]`) und das Ergebnis mit Datum dahinterschreiben; Geräteversuche
zusätzlich ins `logbuch.md`. Am 2026-12-17 neu geschrieben: Überholtes ist gestrichen, siehe [Was gestrichen wurde](#was-gestrichen-wurde). Die alte,
ausführliche Liste steht im [Archiv](offene-tests-archiv.md).

## Release 1.32.0 (Kernel r340 mit NFC), veröffentlicht in der Nacht zum 2027-01-01

Testrunde mit dem Nutzer am 2026-12-31 ab 23:30. Er will den Rest ungeprüft veröffentlichen. Zu den offenen Punkten sagte er, es passe alles, im Protokoll fand sich davon aber keine Spur; sie gelten darum weiter als ungeprüft.

- [x] Pakete eingespielt, keine neuen gescheiterten Dienste – 2026-12-31 23:23
- [x] Oberfläche, Firefox und Kamera ohne Bildfehler (`mesa` r101) – Nutzer 2026-12-31
- [x] Kernel r340: Geräteprüfung im RAM und NFC-Chip – bestanden 2026-12-31 23:23
- [x] Kernel r340 fest in Slot a, Kaltstart, Geräteprüfung – bestanden 2026-12-31 23:29
- [ ] Bankkarte, zweimal Einschalttaste, Wischen, Zurück-Geste mit r340 (mit r958 bzw. r339 und inhaltlich gleichen Paketen am selben Abend bestanden)
- [ ] Kamera: Gegenlicht antippen, Frontkamera, 20 Sekunden Video, Foto mit Blitz, unter einer Lampe keine Streifen
- [ ] Energieseite zeigt das aktive Profil
- [x] `oriole-sensors` 1.1.1 ohne Kompass: Drehung und automatische Helligkeit – Nutzer 2026-12-31
- [x] Bankkarte mit r340 und dem veröffentlichten Bau von `neard` – bestanden 2026-12-31 23:53, 72 Erkennungen ohne Fehler
- [x] Bildschirmtastatur geht wieder auf (Nutzer, in der Nacht zum 2027-01-01); davor hatte sich ibus in `~/.config/kwinrc` eingetragen
- [x] Kompass: **durchgefallen**, zeigt nichts an; aus dem Release genommen (`oriole-sensors` 1.1.1), [Befund](e/2026-12-30-kompass.md)
- [ ] Musik bei dunklem Bildschirm ohne Kabel (mit Ton, nur mit Zustimmung)
- [ ] Schlafstrom über Nacht mit NFC

## Updates mit Rückweg (#9, #24)

- [x] **Systemupdate und Rückweg am Handy** mit `oriole-system` 1.9.0 – **2026-12-22 15:00 bestanden:** 119 Änderungen in 80 s, Neustart, Geräteprüfung
  14 von 14; `--rollback` in 27 s, alle 107 546 Paketdateien wie vorher, Neustart, wieder 14 von 14.
- [x] Dasselbe Update dauerhaft eingespielt mit `oriole-system` 1.9.0 – 2026-12-22 15:05, Geräteprüfung bestanden.

## Systemupdate vom Jahreswechsel (Python 3.15), vorbereitet 2026-12-31

- [x] [Acht Schritte](2026-12-31-systemupdate.md#ablauf-am-handy) – bestanden 2026-12-31 20:12, Geräteprüfung 14 bestanden
- [x] Tiefschlaf: bei der Prüfung scheiterte einer von drei Versuchen – geklärt 2026-12-31, bekanntes „Not supported“ (−95) durch ein Weckereignis beim Einschlafen, 1 von 31 an diesem Tag

## Linux 7.3.11 (#47) und mesa 26.3.3 (#48), Testkernel r953

- [x] **Bootconfig, gleich nach dem RAM-Start:** `journalctl -k -b | grep -i bootconfig` zeigt „Load bootconfig“, `grep slot_suffix /proc/bootconfig` den Slot. Bei „Failed to parse bootconfig“ nicht flashen (so bei r952 am 2026-12-24, in r953 korrigiert). – bestanden 2026-12-24
- [x] Geräteprüfung im RAM: `KVER=7.3.11 tools/abnahme/abnahme.sh 953 ram --ohne ton,pakete` – bestanden 2026-12-24
- [x] **Akkumodell nach langer PIN-Wartezeit** (2026-12-24 17:03 mit r952 bestanden, Wurzel erst nach 384 s offen; RAM-Start ohne `FDE_TESTKEY`, gut eine Minute länger warten): debugfs `max77759-fg` „Erkennung: fertig“, rund 480 Zyklen, Endspannung −30 mV
- [x] Kernel r339 nach dem ersten Kaltstart: `tools/abnahme/abnahme.sh jetzt --ohne ton` – bestanden 2026-12-24 20:35
- [x] mesa 26.3.3: Oberfläche sieht gut aus (Nutzer, 2026-12-24)
- [ ] mesa 26.3.3: im Alltag auf Bildfehler in Kamera und Firefox achten (alte Kacheln wären der Fehler, den unser Patch verhindert)

## Hotspot (#42) und SIM-PIN (#37), Pakete der nächsten Fassung

- [x] Hotspot über den Knopf, neben WLAN und nur über Mobilfunk, mit einem zweiten Handy (2026-12-24)
- [x] Ladegrenze in den Einstellungen unter „Energie“ (2026-12-24)
- [x] `plasma-nm` 6.8.4-r100 (#49): Hotspot fünfmal per `nmcli` an und aus, Oberfläche läuft durch (2026-12-24)
- [x] `plasma-nm` 6.8.4-r100 (#49): dieselben Aufrufe wie der Hotspot-Knopf (`createHotspot`, `stopHotspot`) in der Sitzung, dreimal an und aus, Anzeige danach „aus“, Oberfläche läuft durch (2026-12-25)
- [x] `rtkit-daemon` mit `oriole-system` 1.12.0 (auf dem Handy seit 2026-12-25 15:13) läuft nach mehreren Tagen mit Schlaf noch – bestanden 2026-12-31: seit 25.12. 15:13 ohne Neustart und ohne Fehler, dazwischen 1253 Schlafvorgänge
- [x] Hotspot ohne Gerät geht nach 10 Minuten von selbst aus (2026-12-24, 601 s)
- [x] (2026-12-24, alles bestanden) Kernel r338 nach dem ersten Kaltstart: `tools/abnahme/abnahme.sh 338 --ohne ton,pakete`
- [ ] SIM-PIN mit PIN und PUK griffbereit: Abfrage einschalten, neu starten, PIN am Handy eingeben, Netz und Daten prüfen, Abfrage wieder ausschalten. Die PIN nie über die Kommandozeile

## Zweiter Anruf, 2G, USSD, Mailbox, Kartenschacht (#37, #38, #41), `oriole-modem` Zweig `sim-slot`

Nur am PC geprüft. Reihenfolge, Befehle und Rückweg: [Anleitung](telefonie/2026-12-29-zweiter-anruf-2g-ussd.md#prüfung-am-handy).

- [ ] Ohne Anruf: `tools/probes/telephony-check.py` (Repo `oriole-modem`) zeigt nach dem Neustart überall `ok`
- [ ] Normaler Anruf in beide Richtungen wie bisher
- [ ] Zweiter Anruf: ablehnen, halten und annehmen, wechseln, auflegen und annehmen; der erste geht nie verloren
- [ ] Anruf nur über 2G in beide Richtungen, beide Seiten hören sich
- [ ] `*100#` über LTE
- [ ] Mailbox-Hinweis nach einem verpassten Anruf mit Nachricht
- [ ] Kartenschacht mit einer SIM-Karte

## Ton bei dunklem Bildschirm und Internetanrufe (#43), `oriole-system` Zweig `sound-awake`

**Auf dem Handy seit 2026-12-31 18:45** (aus der Ferne eingespielt, Dienste laufen, noch nicht ausprobiert).

- [ ] Alter Stand: Musik an, Kabel ab, Bildschirm aus, 90 s – bricht sie ab? Neuer Stand: läuft 10 Minuten weiter, danach schläft das Handy
- [ ] [Selbsttest](2026-12-29-internetanrufe.md#selbsttest): kurz, Bildschirm aus, 20 Minuten; Echo nur nach Absprache (laut)
- [ ] Schlafstrom über Nacht unverändert

## Linux 7.4, Testkernel r955

- [ ] [Sieben Schritte](2026-12-29-kernel-7.4.md#prüfung-am-handy), besonders GPS, Fingerabdruck und Tiefschlaf

## NFC (#45), Testkernel r958

- [x] Chip, Karte erkennen, Runden, Kamera und Lampe währenddessen, Schlaf mit Karte – bestanden 2026-12-31 mit r958 und einer Bankkarte
- [ ] Lesen, Schreiben, Link antippen mit einer NTAG-Karte; Schlafstrom über eine Stunde. Rest der [zehn Schritte](nfc/2026-12-29-nfc.md#prüfung-am-handy), braucht eine NFC-Karte (NTAG) und USB

## Wischen (#39), Gesten (#16), App-Satz und Abgleich (#40), Pakete vom 2026-12-29

- [x] Schritt 1 eingespielt, Oberfläche läuft ohne Absturz (2026-12-31, aus der Ferne)
- [x] Wischen mit `plasma-mobile` r102 – bestanden 2026-12-31 (Nutzer), auch nach der Einschalttaste mitten im Wisch; das „verwaschene“ Bild war der Unschärfe-Effekt fürs Hintergrundbild, jetzt „Keiner“: [Schritte](bedienung/2026-12-29-verlorene-wische.md#prüfung-am-handy)
- [ ] Gesten, App-Satz, Kontakte und Termine: [Schritte](bedienung/2026-12-29-gesten-und-apps.md#prüfung-am-handy)
- [x] Hotspot bei ausgeschaltetem WLAN einschalten, danach ist das WLAN wieder aus – bestanden 2026-12-31 (Nutzer)
- [x] Zurück-Geste und Tippen am Rand mit KWin 6.8.4-r5 (#50) – bestanden 2026-12-31 (Nutzer)
- [ ] Energieseite zeigt das aktive Profil
- [x] Zweimal Einschalttaste aus dem entsperrten Handy: Kamera geht direkt auf, die vier Sicherheitsfälle bestanden (2026-12-31 21:12, `powerdevil` r103, `oriole-plasma` 20261231-r900)

## Android-Apps (#8), drei Pakete vom 2026-12-30

**Auf dem Handy seit 2026-12-31 18:45** (aus der Ferne eingespielt, Dienste laufen, noch nicht ausprobiert).

Vorher prüfen: `apk add --simulate` mit den drei Dateien darf nur ATL, `bionic_translation`, `art_standalone` und `libandroidfw` ändern. Bericht und Rückweg:
[Android-Apps](2026-12-30-android-apps.md). Nur Apps aus F-Droid oder vom Hersteller, denn sie sehen das ganze Home-Verzeichnis.

- [ ] Zuerst: fünfmal hintereinander eine App starten und schließen. Bricht der Start zufällig ab (unter Emulation tat er das), zurück auf Alpines Pakete und melden
- [x] ATL r102: F-Droid bleibt im Hintergrund ruhig – bestanden 2026-12-31, 16 Minuten offen, 2 Aufrufe der Aufgabenplanung statt rund 38 000
- [ ] F-Droid startet noch und installiert eine App
- [ ] Signal (Datei von signal.org) startet bis zur Seite „Telefonnummer“; Tippen, Tastatur und Zurück-Geste gehen. **Anmelden nur, wenn der Nutzer das will:** mit derselben Nummer meldet es das Signal auf dem anderen Handy ab
- [ ] Molly (Datei von molly.im): „No thanks“, „Link your account“, der QR-Code erscheint. **Der Nutzer will das (2026-12-30) und verknüpft selbst:** Signal auf dem anderen
  Handy → Einstellungen → Verknüpfte Geräte. Danach: Nachricht in beide Richtungen, Benachrichtigung, Neustart der App
- [ ] **Push im Schlaf, ohne Konto:** `apk add kunifiedpush`, in den Einstellungen unter „Push-Benachrichtigungen“ ntfy eintragen (`https://ntfy.sh` oder ein eigener Server), UP-Example aus F-Droid
  neu installieren (der Dienst für den Start im Hintergrund entsteht erst mit dem neuen ATL), „Register“, „Send notification“. Danach App schließen, Bildschirm aus, 5 Minuten
  warten und an die angezeigte Adresse senden: Benachrichtigung muss kommen, kein Fenster, Handy schläft wieder ein
- [ ] Bedienung flüssig? Die Zeichenfläche läuft über GTK mit panfrost, im Container war es die Grafik des PCs
- [ ] Strom: App offen, Bildschirm aus. Das Handy muss trotzdem einschlafen

## Kamera bei Lampenlicht, libcamera r961 vom 2026-12-30

- [ ] [Fünf Schritte](kamera/k6/2026-12-30-flimmern.md#prüfung-am-handy), braucht eine Leuchtstoffröhre oder eine einfache LED-Lampe

## Kamera: Antippen, libcamera r963 und `plasma-camera` r105 vom 2026-12-30

**Auf dem Handy seit 2026-12-31 18:45** (aus der Ferne eingespielt, Dienste laufen, noch nicht ausprobiert).

- [x] Antippen stellt nah und fern scharf – bestanden 2026-12-31 (Nutzer)
- [ ] Die übrigen der [sieben Schritte](kamera/k6/2026-12-30-antippen.md#prüfung-am-handy): Gegenlicht, Wegschwenken, Frontkamera, Video, Foto mit Blitz

## Sendeleistung am Körper, `oriole-system` r903 und `oriole-sensors` r902 vom 2026-12-30

- [ ] [Neun Schritte](e/2026-12-30-sendeleistung.md#prüfung-am-handy); Schritt 1 **vor** dem Einspielen, Anruf nur mit Zustimmung

## Kompass, `oriole-sensors` r901 vom 2026-12-30

**Auf dem Handy seit 2026-12-31 18:45** (aus der Ferne eingespielt, Dienste laufen, noch nicht ausprobiert).

- [ ] [Sechs Schritte](e/2026-12-30-kompass.md#prüfung-am-handy), braucht einen zweiten Kompass (anderes Handy) und GPS-Empfang

## Kamera mit Blitz (#14) und Wärmeschutz (#44), Testkernel r948, libcamera r958, Plasma Camera r103

- [x] **Blitz „On“ und „Auto“ im Hellen** – 2026-12-24 mit dem Nutzer bestanden.
- [x] **Blitz „Auto“ im Dunkeln** – 2026-12-24 08:34 bestanden: Blitz, Foto nach 4,3 s gespeichert (Motiv in etwa 15 cm, Autofokus dabei an der Zeitgrenze).
- [x] **Schärfe ohne Blitz** – 2026-12-24 08:34 bestanden: zwei Fotos scharf, eines hat 0,5 s auf den Autofokus gewartet.
- [ ] **Sperren bei offener Kamera:** Einschalttaste, 10 Sekunden warten, entsperren. Erwartet: Bild wieder da, gleiche Kamera.
- [x] **Wärmebremse** mit vorgegebener Temperatur – 2026-12-24 bestanden.
- [x] **Wärmebremse bei echter Hitze** – 2026-12-24 08:38 bestanden: griff mit offener Kamera-App ab 43 Grad und löste sich beim Abkühlen.
- [ ] **Wärmebremse im Alltag:** Bleibt das Handy bei langem Filmen oder Spielen spürbar kühler, und läuft es dabei noch flüssig genug?

## Verschlüsselung (#10 geschlossen 2026-12-20, V9 am 2026-12-19)

- [x] Strom im Schlaf mit verschlüsselter Wurzel ohne Bedienung messen – **2026-12-20 bestanden mit Kernel r329: 14 mA** in einer Stunde (WLAN im Schlaf aus, Mobilfunk an); vorher 44 mA, weil `gs101-mif` beim PIN-Warten aufgab (DRAM auf VDD2H). Mit WLAN im Heimnetz 174 mA → Issue #34; Modem ≈ 30 mW im Schlaf → #3
- [ ] Abbruch beim ersten Start aus Slot b (2026-12-19 20:26, 1–2 s nach der Umschaltung) – tritt er wieder auf?
- [x] Titan-Drosselung (Issue #31) mit der neuen `scripts/fde-pin-probe.sh` bestätigen – **2026-12-19 22:23 bestanden** (zweimal, auch mit der Hook-Schleife von 0.1.3) (Testplatz 62, ~2 min): erwartet „Next attempt in 60 s“ nach dem 5. verschiedenen Fehlversuch, danach „Too many attempts“, nach dem Warten öffnet die PIN (REA: `docs/e/2026-12-19-titan-weaver-drosselung.md`)
- [ ] Testschlüssel (LUKS-Platz 1) vor dem Alltag entfernen; eigene PIN statt der Test-PIN

## Videos und Videocodec (Kernel r331, 2026-12-22)

- [ ] **Video in Schleife (Kernel r332):** ein kurzes Video in Firefox mehrmals von vorn laufen lassen und darin springen. Erwartet: friert nicht mehr ein.
- [ ] **Video ansehen:** ein YouTube-Video in 1080p in Firefox, einige Minuten im Vollbild. Läuft es flüssig, bleibt das Handy kühler als vorher, stimmen Bild und Ton zusammen?
- [ ] **Video aufnehmen mit Plasma Camera:** je 20 Sekunden hochkant und quer, mit Haupt- und Frontkamera, bei Tageslicht. Auf dem Handy und am Rechner ansehen: Lage richtig, flüssig, Ton vollständig.
- [ ] **Video aufnehmen mit Snapshot:** ebenso.
- [ ] **WLAN:** verbindet nach dem Neustart von selbst (jetzt mit WPA3) und bleibt über Nacht verbunden. Rückweg: `nmcli c modify "Heimnetz 5G" 802-11-wireless-security.pmf disable`.

## Wecker (#40, `oriole-plasma` 1.3.0, 2026-12-22)
- [ ] **Wecker mit Ton, ohne Kabel:** Handy stumm schalten, in der Uhr einen Wecker auf in 5 Minuten stellen, Bildschirm aus, liegen lassen. Erwartet: klingelt hörbar, Bildschirm geht an,
  bis zum Abstellen; danach ist das Handy wieder stumm. Nur die Lautstärke in Ruhe lassen: Drop-in `Environment=ORIOLE_ALARM_SOUND=off` für `oriole-alarm`.

## Datensicherung (#36, 2026-12-22)

- [x] **Lauf zu Hause**, von Hand ausgelöst: vollständig (2026-12-22 23:28).
- [x] **Selbsttätiger Lauf** (2026-12-24 15:03 bestanden, Testmeldung auf dem Sperrbildschirm vom Nutzer gesehen): ab dem 23.12. abends das Handy zu Hause im WLAN laden, danach zeigt `sudo oriole-sicherung stand` einen neuen Stand.
- [ ] **Hinweis nach 4 Tagen ohne Sicherung** erscheint auf dem Bildschirm.

## Wischen am Startbildschirm (2026-12-21)

- [ ] **Fällt das Wischen wieder aus** (Hochwischen zur App-Übersicht und seitlich wischen tun nichts, Tippen geht): Uhrzeit merken und Bescheid geben, **bevor** neu gestartet wird – plasmashell schreibt seit 2026-12-21 18:08 jede Berührung ins Journal, daraus lässt sich der hängende Zustand ablesen. Was davor war (Zurück-Geste am Rand, Entsperren per Fingerabdruck, Anruf, Drehen), hilft beim Eingrenzen. Behebung bis dahin: `systemctl --user restart plasma-plasmashell` (oder neu anmelden). Die Protokollierung danach wieder abschalten (`logbuch.md`, 2026-12-21).

## WLAN im Schlaf und KDE Connect (#34 geschlossen 2026-12-20)

- [x] **Strom im Schlaf mit WLAN und Mobilfunk an (#3)** – 2026-12-22 13:00–14:01, eine Stunde statt einer Nacht (Wunsch des Nutzers), Kabel ab nachgestellt:
  Schlaf 24,5 mA, gesamt 28 mA, 6 Weckvorgänge. Mit WLAN aus (Nacht zum 2026-12-21, ohne Kabel) waren es 23,4 und 24,5 mA.
- [ ] KDE Connect mit einem gekoppelten Gerät (z. B. dem x1): Benachrichtigungen und Dateiversand gehen, auch nachdem das Handy geschlafen hat; ein noch nicht gekoppeltes Gerät erscheint nach „Aktualisieren“.

## libcamera 0.8.0 (r54, 2026-12-19)

- [ ] **Snapshot mit allen drei Kameras:** Vorschau, Umschalten Haupt-/Ultraweit-/Frontkamera, je ein Foto; bei der Hauptkamera scharfstellen auf etwas Nahes und etwas Fernes. Farben und Helligkeit wie bisher? Rückweg: `sudo apk add ~/kt/lc53/*.apk` (libcamera r53 und `oriole-camera-android` r1 gehören zusammen), `world` aus `/etc/apk/world.vor-lc54`.

## Phosh und Anmeldebildschirm ohne eigene Forks (2026-12-18)

- [ ] **Snapshot** (seit libcamera r52, 12:15): findet die Kameras wieder, Umschalten zwischen Haupt-, Ultraweit- und Frontkamera, zwei Fotos hintereinander. Rückweg: `~/kt/lc51/`.
- [ ] **Nach dem nächsten Neustart** (mesa 26.3.2, networkmanager r102, gst-plugins-base 1.28.9 seit 11:50): Anmeldebildschirm und Plasma sehen normal aus, Bildschirm flüssig; mobile Daten bleiben über eine Nacht im Schlaf verbunden (Push-Nachrichten kommen an); in Snapshot zwei Fotos hintereinander. Rückweg: `~/kt/forks-vor/`.
- [ ] **Anmeldebildschirm** (phrog, jetzt mit phosh 0.59): erscheint, Anmelden in Plasma Mobile und in Phosh geht. Rückweg: `~/kt/vor-forks/`.

## Kamera, Telefonie und Fingerabdruck aus den eigenen Paketen (`oriole-camera`, `oriole-modem`, `oriole-fingerprint`, 2026-12-18)

- [ ] **Fingerabdruck:** Bildschirm mit dem Daumen entsperren (Vibration wie vorher), Symbol am Sperrbildschirm sichtbar.
- [ ] **Telefonie:** SMS empfangen und senden; beim nächsten Anruf, den du sowieso führst, Lautstärketasten im Gespräch (gingen bis Modem r12 wegen eines Fehlers nicht) und Bildschirm am Ohr.
- [ ] **Kamera:** ein Foto mit jeder der drei Kameras in Snapshot. Rückweg für alle drei: `~/kt/r74/` (Modem r12, Fingerabdruck r5), `gcam-google-oriole` r3 im apk-Cache.

## Oberfläche aus den eigenen Paketen (Gerät r73, `oriole-plasma`, `plasma-mobile-back-gesture`)

- [ ] **Nach dem Anmelden in Plasma Mobile:** Zurück-Geste vom linken und rechten Rand (Pfeil, Tick), Tippen am Rand geht an die App, automatische Helligkeit wie gewohnt. Rückweg: `~/kt/r72/` (Gerät r72 + `device-google-oriole-zurueck` + `kwin-rand-google-oriole`).

## Ton und GPS aus den eigenen Paketen (Gerät r72, `oriole-audio`, `oriole-gnss`, Modem r12)

- [ ] **Musik über den Lautsprecher:** klingt wie vorher (voll, Stereo)? In den Toneinstellungen heißt das Gerät jetzt „Speaker“.
- [ ] **Beim nächsten Anruf:** Ton am Ohr und auf Lautsprecher wie vorher, Lautstärketasten wirken (Sprachaufbereitung jetzt aus `oriole-audio`).

## Kernel 7.3.9 (r323, geflasht 2026-12-18)

- [x] **Kurz durchprobieren:** Bildschirm und Touch, Ton, eine Kamera, Taschenlampe. **WLAN einschalten:** verbindet es sich, und bleibt es nach einer
  Weile mit dunklem Bildschirm verbunden? (Im RAM-Test war WLAN aus.) Rückweg bei Problemen: `stock/haupt-r322/` + Paket r322. Ergebnis: passt (Nutzer, 2026-12-18).

## Sensoren aus dem eigenen Paket (Gerät r70, `oriole-sensors` 1.0.1, installiert 2026-12-18)

- [x] **Nach dem Einspielen und einem Neustart:** Bildschirm dreht sich, automatische Helligkeit reagiert auf Licht, im Gespräch geht der Bildschirm
  am Ohr aus. Erwartet: alles wie vorher. Geprüft am Gerät: `8 scripts loaded`, alle drei Sensoren am D-Bus; Drehen, Licht und Ohr: geht (Nutzer, 2026-12-18).

## Fingerabdruck und Tastatur

- [x] **Entsperren mit dem Daumen** am Sperrbildschirm: geht (Nutzer, 2026-12-17).
- [ ] **Entsperren am Morgen** nach einer Nacht ohne Kabel, und wie oft der erste Versuch trifft. Ein fremder Finger darf nicht entsperren.
- [x] **Vibration beim Fingerabdruck:** vom Nutzer abgenommen (2026-12-17).
- [ ] **Zweiten Finger anlernen** über Einstellungen → Benutzer, diesmal ohne Fehlermeldung.
- [x] **Äußere Tasten** (Q, A, Ü, Ä) mit dem Finger: geht (Nutzer, 2026-12-17).
- [x] **Tippen ganz am Bildschirmrand in Apps** (Gerät r67), Zurück-Geste wie gewohnt: vom Nutzer abgenommen (2026-12-17).

## Telefonie

- [x] (2026-12-22: passt, Nutzer; Tasten am Hörer und Bildschirm am Ohr auch im Mitschnitt) **Testanruf von etwa einer Minute (#1)**, mitgeschrieben mit `call-watch.py`: am Ohr leiser und lauter durch alle 7 Stufen, dann Lautsprecher und
  dort ebenso, einmal die Einschalttaste. Erwartet: Balken auf dem Bildschirm, Gegenseite hört kein Echo, Musiklautstärke danach unverändert. Zum
  Schluss Handy ans Ohr und die Gegenseite legt auf: Bildschirm geht beim Wegnehmen an. Der Lautsprecher ist seit 2026-12-22 wieder rund
  6,5 dB lauter ([warum, und Rückweg](telefonie/2026-12-17-gespraechslautstaerke.md)).
- [x] (2026-12-22: abgeschlossen, Test nach langem Schlaf laut Nutzer nicht nötig) **Anruf bei schlafendem Handy (#2)** (Display seit einigen Minuten aus, kein Kabel): klingelt es, lässt er sich annehmen, hören sich beide? Kein eigener
  Testanruf nötig, der nächste gewöhnliche genügt; danach `scripts/anrufe-im-schlaf.py`. Nach 30 s Schlaf ging es am 2026-12-21
  ([Auswertung](telefonie/2026-12-16-modem-dienst.md)).
- [ ] **Klingeln stumm:** beim Klingeln eine Lautstärketaste drücken. Erwartet: Ton aus, Anruf läuft weiter, der nächste klingelt wieder.
- [ ] **SMS von einem anderen Handy:** erscheint sie in „Unterhaltungen“ mit Hinweis?
- [ ] **Unterwegs ohne WLAN:** mobiles Internet, Nachricht bei dunklem Display in wenigen Sekunden, zu Hause Wechsel zurück ins WLAN.
- [x] **Warnmeldungen (#13), Ton anhören** – entfällt, vom Nutzer am 2026-12-22 gestrichen ([…]). Der Ton lief einmal um 12:23, sein Klang ist nicht beurteilt.
- [x] **Warnmeldungen, Strom im Schlaf** mit `oriole-modem` 1.2.0 – 2026-12-22 18:09–19:09, eine Stunde statt einer Nacht (Wunsch des Nutzers), Kabel ab nachgestellt:
  Schlaf und gesamt je 26 mA, 4 Weckvorgänge. Vergleich vom Mittag am selben Ort: 24,5 und 28 mA, 6 Weckvorgänge, also gleich im Rahmen der Messgenauigkeit.
- [ ] **Warnmeldungen, echter Empfang** am bundesweiten Warntag (9.9.2027).

## Laden und USB-C

**Nebenbei prüfen lassen:** `sudo ./geraete-protokoll.py start` (aus `scripts/`, nach jedem Neustart einmal). Es schreibt jedes Ladegerät, USB- und Bluetooth-Gerät mit,
das im Alltag angesteckt oder verbunden wird, und `zeigen` sagt zu jedem, ob es passt und was noch nie dran war. Es weckt das Handy nicht.

Je Netzteil etwa 1 Minute stecken lassen, dazwischen 10 Sekunden abziehen. Auswertung danach im Kernelprotokoll („Laden:“, „BC1.2:“).

- [ ] **USB-A-Netzteil mit USB-A-auf-C-Kabel:** lädt, nach 3 s bis 1500 mA.
- [x] **Rechner mit USB-A-auf-C-Kabel:** lädt – 2026-12-23 mit Testkernel r945: der Anschluss meldet sich als Ladeanschluss (CDP), 1500 mA; über USB-C 3 A, achtmal an- und abgesteckt.
- [ ] **USB-C-Netzteil mit Power Delivery:** 9 V, bis 2200 mA.
- [ ] **Ausschalten am Kabel:** Akkusymbol mit Prozent, nach 12 s dunkel; Einschalttaste kurz = an/aus, 2 s halten = Start.
- [ ] **Ausgeschaltet ans Netzteil stecken:** dieselbe Anzeige; Kabel ab: nach 10 s ganz aus.
- [ ] **USB-C-Kopfhörer oder Adapter mit eigenem Wandler:** Ton im Kopfhörer.
- [ ] **USB-Stick oder Tastatur mit Adapter:** wird erkannt; danach lädt das Handy normal. Mit einem zweiten Handy am 2026-12-24 bestanden (Testkernel r948: lädt am Pixel 6, wird als USB-Gerät erkannt), die Änderung am USB-C-Treiber vom 2026-12-23 ist damit geprüft.

## Ton und Vibration

- [ ] **Lautsprecher:** Musik, Video und Sprache, auch leise. Erwartet: voll, Stereo (oben links, unten rechts), kein Kratzen, auch nicht beim Abziehen des Kabels.
- [ ] **Querformat:** Video quer ansehen, einmal nach links und einmal nach rechts gedreht. Erwartet: links bleibt links (ab `klang-google-oriole` r2).
- [ ] **Aufnahme aus einer App:** Sprachaufnahme und Video in Snapshot, am Rechner anhören. Die ersten 0,08 s sind still, so lange laufen die Mikrofone an.
- [ ] **Vibration** (ab Kernel r318, Gerät r65): Nachricht, Wecker, Tastatur. Erwartet: deutlich, abgestuft, nicht zu laut. Zu stark:
  `echo 80 | sudo tee /sys/class/leds/vibrator/device/dig_scale` (0 = wie Android, 80 = −10 dB) und Bescheid geben.

## Bluetooth und WLAN

- [ ] **Bluetooth-Kopfhörer:** Musik 10 Minuten ohne Aussetzer, auch bei dunklem Display (ab Kernel r335 mit 4 Mbaud; mit einem Rechner als Gegenstück am 2026-12-22 in Ordnung).
- [ ] **Telefonieren über Headset oder Auto** (ab Kernel r322, Modem r11): Gespräch wandert ins Headset, beide hören sich, Annehmen und Auflegen am Headset, Lautsprecherknopf hin und zurück. Auch bei schlafendem Handy. [Was schon geprüft ist](bt/2026-12-17-telefonieren-bluetooth.md).
- [ ] **Bluetooth-Tastatur oder Uhr:** verbindet, Eingaben kommen an, weckt nach dem Schlaf.
- [ ] **WLAN im Schnellmenü 5× aus und an:** verbindet jedes Mal wieder.
- [x] **WPA3:** geht ab Kernel r331, am Heimrouter mit 5 GHz und an einem Test-Zugangspunkt (2026-12-22, [Notiz](wlan/2026-12-22-wpa3-sae.md)).
- [ ] **802.1X**, falls ein solches Netz da ist.
- [ ] **Router kurz aus:** das Handy verbindet sich danach von selbst.

## Anzeige und Kamera

- [ ] **Sonnenmodus:** draußen in praller Sonne, automatische Helligkeit an. Erwartet: deutlich heller, nach spätestens 5 Minuten zurück.
- [ ] **Energiesparmodus** (ab Kernel r318, Gerät r65) einschalten und scrollen: 60 statt 90 Hz, ohne Flackern beim Umschalten.
- [ ] **Video mit 24 bis 30 Bildern pro Sekunde:** läuft ruhig; nach etwa 2 s 60 Hz, beim Antippen sofort wieder 90 Hz.
- [ ] **Fotos in Snapshot** mit allen drei Kameras: drinnen, Gegenlicht, dunkel, draußen. Achten auf: Farben, Rauschen, Schlieren beim Schwenken, gleich
  helle Ecken auf weißer Wand.
- [ ] **Autofokus der Hauptkamera:** nah (10 bis 20 cm), Raum, draußen, Wechsel dazwischen. Erwartet: scharf in unter 0,5 s.
- [ ] **Vergleich mit dem Pixel 10** (gleiche Szene).

## Alltag

- [x] **Eine Nacht mit Funk, ohne Kabel**, ohne WLAN (2026-12-21): Schlaf 23,4 mA, gesamt 24,5 mA; davon Modem im LTE-Ruhebetrieb etwa 7 mA (#3).
- [ ] **Voller Lade- und Entladezyklus:** Ladestand ohne Sprünge, kein Ausschalten bei angezeigtem Rest.
- [ ] **Navigation:** Karten-App mit GPS offen, Display aus, 15 Minuten warten. Erwartet: danach wieder Positionen. Findet sie nichts, sofort
  `systemctl status geoclue` ansehen: „activating“ hieß bisher zweimal, dass der Dienst hängt.
- [ ] **Sudo-Passwort des Handys ändern** (stand bis `c5e5d76` im Klartext im Repo und bleibt im Verlauf).

## Kann Claude allein, sobald Zeit ist

- [ ] glmark2 mit 848 MHz (braucht eine entsperrte Sitzung)
- [ ] Rauschmessung der Hauptkamera (braucht Tageslicht, `tools/rauschen/rauschen_gn1.py`)
- [ ] WLAN-Modul entladen und danach Tiefschlaf: nur, wenn der Nutzer am Handy ist (Hänger möglich, Einschalttaste 30 s)
- [ ] Zeitvergleich GPS mit und ohne SUPL (braucht freien Himmel)

## Was gestrichen wurde

| Punkt der alten Liste | Grund |
|---|---|
| „deep zur Vorgabe machen?“, „S.2.3 deep (r188)“, „deep mit abgeschaltetem MIF“ | seit Gerät r34 (2026-11-25) Vorgabe, im Alltag bestätigt |
| Alltagstests zu r167, r176, r179/r180, r190, r191, r217, r245 bis r248, r253 bis r256, r271 | seit Wochen im Alltag gelaufen, keine Fehler gemeldet |
| „Kernel r247 im RAM starten, Schlafstrom zerlegen“ | erledigt 2026-11-24 ([Zerlegung](suspend/2026-11-24-odpm-deep-zerlegung.md)) |
| Sensortakt `cis_clk1` (K.1-Behelf) | Behelf seit r215 entfernt |
| Review-Minors K.4 | M1 bis M6 in Kernel r316; M7 (libcamera) ist reine Kosmetik |
| Temperaturspitze, „Reststrom im deep“, Reset beim Einschlafen (r246) | durch r214, 12 mA im Alltag und r262 (Takt-Teiler) überholt |
| Touch nach Display aus/an und nach deep | Ursache behoben (r262), seitdem keine Meldung im Alltag |
| Strom mit/ohne WLAN, mit/ohne Bluetooth, NFC-Schiene | Schlafstrom liegt auf Androids Niveau; Bluetooth „aus“ schaltet seit r314 ganz ab |
| BLE-Suche | gefunden 2026-12-17: je Suche 9 bis 11 Geräte, auch nach 8 Schlafzyklen |
| Einzelbild-Versuche K.2/K.3 | vom Videobetrieb abgelöst |

- [ ] **Kaltstart-Abbruch (seit 2026-12-19):** Startet das Handy nach der PIN von selbst neu, Uhrzeit melden; das Journal des Starts zeigt dann mehr als bisher (`docs/2026-12-22-r331-kaltstart.md`).
