# Pixel 6 mit postmarketOS (Nura)

[Short English version](README.en.md)

Linux statt Android auf dem Google Pixel 6 (`google-oriole`, Tensor gs101). Grundlage ist [Nura](https://nura.eco), früher postmarketOS. Ziel ist ein Handy für den Alltag, das sich so verhält wie unter Android.

> [!IMPORTANT]
> **Fragen und Fehler bitte nur hier melden: [Issues in diesem Repo](../../issues). Niemals bei Nura oder postmarketOS.**
>
> Code und Texte sind größtenteils mit KI (Claude) entstanden. Nura [verbietet KI-generierte Beiträge](https://docs.nura.eco/policies-and-processes/development/ai-policy.html), und das ist zu respektieren:
> - nichts von hier dort einreichen, auch nicht in Teilen oder umgeschrieben
> - dort keine Hilfe zu diesem Projekt suchen, weder im Issue-Tracker noch im Chat
> - Fehler zuerst hier melden, auch wenn unklar ist, woher sie kommen
>
> Dies ist kein offizielles Projekt von Nura, postmarketOS oder Google.

> [!WARNING]
> **Notrufe wurden nie getestet. Verlass dich dafür nicht auf dieses Handy.** Alles geschieht auf eigene Gefahr: Beim Installieren gehen alle Daten verloren, und einige Werkzeuge greifen direkt auf die Hardware zu. Vor dem ersten Versuch die Warnungen in der [Anleitung zum Nachbauen](docs/nachbauen.md#warnungen) lesen.

## Stand

Stand 2026-12-16, Kernel r313, Gerätepaket r57.

| Bereich | Stand |
|---|---|
| Display, Touch, GPU | geht, 90 Hz, eigener Displaytreiber |
| WLAN, Bluetooth, GPS | geht |
| Schlafen und Akku | etwa 12 mA im Schlaf, so viel wie unter Android; mit eingeschaltetem Mobilfunk noch nicht gemessen |
| Laden | wie unter Android, an verschiedenen Netzteilen noch nicht getestet |
| Kameras | alle drei, mit Autofokus |
| Lautsprecher, Mikrofon, Vibration, Taschenlampe | geht |
| Sensoren | Drehung und automatische Helligkeit gehen, Näherungssensor noch nicht angebunden |
| Mobiles Internet, SMS | geht, getestet in einem deutschen LTE-Netz |
| Anrufe (VoLTE) | erstes Gespräch hat geklappt; Lautsprecher zu leise, Lautstärke nicht einstellbar, ankommende Anrufe ungetestet |
| Fingerabdruck, NFC | geht nicht |

## Wo steht was?

| Ich möchte … | Hier entlang |
|---|---|
| wissen, was als Nächstes kommt | [Roadmap: Was zu tun ist](#was-zu-tun-ist) |
| sehen, was schon fertig ist | [Was erledigt ist](#was-erledigt-ist) |
| es selbst bauen | [Nachbauen, fehlende Dateien und Lizenzen](docs/nachbauen.md) |
| Details zu einem Thema lesen | [Dokumentation](#dokumentation) |
| den Verlauf nachlesen | [docs/status.md](docs/status.md) und [logbuch.md](logbuch.md) |
| einen Fehler melden | [Issues](../../issues) |

In ein Issue gehören: Kernel- und Paketversion (`uname -v`, `apk list -I | grep oriole`), was du getan hast, was passiert ist und der passende Auszug aus `journalctl -b`. **Vorher Persönliches entfernen**, zum Beispiel Rufnummern, IMEI, Seriennummer, WLAN-Namen und Standort.

# Roadmap

## Was zu tun ist

### Fehlt noch für den Alltag

- [ ] **Lautsprecher im Gespräch lauter machen:** Er ist deutlich zu leise, Androids Lautstärkeregelung für Gespräche fehlt noch: [Stand](docs/telefonie/2026-12-16-modem-dienst.md#anrufe).
- [ ] **Lautstärke im Gespräch einstellen:** Die Lautstärketasten wirken noch nicht auf Gespräche.
- [ ] **Bildschirm am Ohr ausschalten:** Er bleibt beim Telefonieren an, der Näherungssensor ist noch nicht angebunden.
- [ ] **Anrufe:** Netz, mobiles Internet und SMS laufen seit 2026-12-16 von selbst, Anrufe über VoLTE lassen sich aufbauen, und das erste echte Gespräch hat geklappt. Es fehlen ankommende Anrufe, die Näherungserkennung am Ohr und Notrufe: [Stand und offene Punkte](docs/telefonie/2026-12-16-modem-dienst.md). Ein anderes Projekt hat Anrufe mit diesem Modem schon geschafft: [Vergleich](docs/telefonie/2026-12-16-vergleich-pixel6-mainline-nura.md).
- [ ] **Akku mit eingeschaltetem Funk:** Verbrauch über Nacht messen, Push-Nachrichten im Schlaf ohne WLAN.
- [ ] **Näherungssensor:** Er liefert Werte, es fehlt die Anbindung an die Oberfläche. Gebraucht wird er vor allem beim Telefonieren: [Protokoll, Werkzeug und Messwerte](docs/e/2026-12-15-sensoren-usf-protokoll.md), [Stufenplan](docs/vorarbeit/2026-11-24-usf-registry-sensoren.md).
- [ ] **Laden an jedem Ladegerät:** Seit 2026-12-16 eingebaut: USB-A-Kabel, schnelles Laden mit 9 V, Grenzen nach Akkutemperatur und volle 100 % statt 85 %. Am Laptop geprüft, der Test an Netzteilen steht noch aus: [Beschreibung und Ergebnisse](docs/e/2026-12-16-laden-wie-android.md), [Testliste](docs/offene-tests.md). Drahtloses Laden ist noch nicht untersucht.
- [ ] **Ausschalten am Kabel:** Das Handy startet nach etwa 30 Sekunden von selbst wieder. Android zeigt in diesem Fall nur eine Ladeanzeige: [Plan, Abschnitt f.1](docs/vorarbeit/2026-11-24-usb-bc12-hsi0-rest.md).
- [ ] **Kopfhörer und USB-Geräte am USB-C-Anschluss:** Im Gerätebaum fehlt die 5-V-Versorgung für angeschlossene Geräte: [Bericht, Abschnitt Audio](docs/e/2026-10-18-e-spike.md).

### Vorhandenes fertig machen

**Ton und Vibration**
- [ ] Lautsprecher: Klangabstimmung im AoC (Waves), Tonformat und Boost-Grenzen wie Android: [Plan, letzter Nachtrag](docs/e/2026-12-15-mikrofon-plan.md)
- [ ] Mikrofon: kurze Lücke am Anfang der Aufnahme schließen, Androids Abstimmung 62 klären: [Plan](docs/e/2026-12-15-mikrofon-plan.md)
- [ ] Gerätedatei `/dev/aoc` absichern, bisher kann sie jedes Programm öffnen: [Vorarbeit, Abschnitt 2](docs/vorarbeit/2026-11-24-kleine-posten.md)
- [ ] Vibration: einstellbare Stärke und Werkskalibrierung des Motors: [Vorarbeit, Abschnitt 1](docs/vorarbeit/2026-11-24-kleine-posten.md)

**Kamera**
- [ ] Autofokus der Hauptkamera mit Androids Schwellen, optische Bildstabilisierung, Rauschmessung bei Tageslicht: [Ledger K.6](docs/kamera/k6/2026-10-25-k6-ledger.md)
- [ ] Restpunkte der Belichtung (Delta-Y, Glättung) und Vergleich mit dem Pixel 10: [Ledger K.5](docs/kamera/2026-10-24-k5a-ledger.md)
- [ ] Blitz für Fotos: [Vorarbeit, Abschnitt 3](docs/vorarbeit/2026-11-24-kleine-posten.md)
- [ ] Kleinere Befunde M1 bis M7 aus der Durchsicht des Kameratreibers: [Ledger K.4](docs/kamera/2026-10-20-k4-ledger.md)

**Funk**
- [ ] Bluetooth: Chip bei „aus“ wirklich abschalten, Schlafverhalten wie Android, Ton für Freisprechen: [Plan](docs/vorarbeit/2026-11-24-bluetooth-stromsparen.md)
- [ ] WLAN: nach einem Treiber- oder Verbindungsfehler selbst wieder hochkommen: [Plan](docs/vorarbeit/2026-11-24-pcie-restpunkte.md)
- [ ] WLAN: Zufalls-MAC einschalten. Der Treiber kann es seit Kernel r259, die Einstellung im Gerätepaket fehlt: [Vorarbeit, Abschnitt 7](docs/vorarbeit/2026-11-24-kleine-posten.md)

**Strom, Anzeige und Temperatur**
- [ ] Unnötige Weckquellen im Wachzustand abstellen (`tuned`, `gvfs-afc`, systemd-oomd): [Messung, letzter Nachtrag](docs/suspend/2026-11-25-odpm-wach-zerlegung.md)
- [ ] Im Energiesparmodus und bei Videos auf 60 Hz wechseln: [90-Hz-Plan](docs/phase5/2026-12-14-5e1-90hz-portierungsplan.md)
- [ ] Höchste Displayhelligkeit für Sonnenlicht, sinnvoll erst mit Lichtsensor: [Vorarbeit, Abschnitt 5](docs/vorarbeit/2026-11-24-kleine-posten.md)
- [ ] Notbremse bei Überhitzung (Kerne ab 108 °C stilllegen). Bisher wurde die Schwelle nie erreicht: [Vorarbeit, Abschnitt 4](docs/vorarbeit/2026-11-24-kleine-posten.md)

**Bedienung**
- [ ] Weitere Gesten wie unter Android. Die Zurück-Geste ist fertig: [Zurück-Geste](docs/bedienung/2026-12-14-zurueck-geste.md)

### Am Gerät prüfen

Diese Dinge sind gebaut, aber noch nicht oder nur kurz im Alltag erprobt. Hier stehen die wichtigsten. Die vollständige Liste mit Anleitung und erwartetem Ergebnis ist [Offene Tests](docs/offene-tests.md).

- [ ] Lautstärke und Klang der Lautsprecher mit Werkskalibrierung (seit r303)
- [ ] Aufnahme und Video mit Ton aus Apps heraus
- [ ] Bluetooth mit Kopfhörern, Tastatur und BLE-Geräten
- [ ] WLAN mit WPA3 und 802.1X, Aus- und Einschalten in Phosh
- [ ] GPS unter freiem Himmel
- [ ] Benachrichtigungen bei ausgeschaltetem Display
- [ ] Fotos in Snapshot: dunkel, Gegenlicht, draußen, alle drei Kameras
- [ ] Akku über einen vollen Lade- und Entladezyklus
- [ ] GPU-Leistung (glmark2) mit 848 MHz

### Pflege

- [ ] Eigene Paket-Abspaltungen bei neuen Alpine-Versionen nachziehen: `libcamera`, `gst-plugins-base`, `gnome-settings-daemon`, `phosh`

### Zurückgestellt oder gestrichen

| Thema | Grund |
|---|---|
| Fingerabdrucksensor | Nicht machbar, der Sensor hängt an der abgeschotteten Trusty-Umgebung ([Bericht](docs/e/2026-10-18-e-spike.md)) |
| NFC | Geringer Nutzen unter Linux, Treiber unklar ([Bericht](docs/e/2026-10-18-e-spike.md)) |
| Always-on-Display | Großer Aufwand, und Phosh hat keine passende Anzeige ([Vorarbeit, Abschnitt 5](docs/vorarbeit/2026-11-24-kleine-posten.md)) |
| Bildprozessor des Tensor-Chips (ISP) | Seine Programmierung ist nirgends offen. Die Kameras laufen stattdessen über libcamera und die GPU ([Untersuchung](docs/kamera/2026-10-20-isp-spike.md)) |

## Was erledigt ist

Die Kürzel in der ersten Spalte sind die Namen, unter denen die Phasen in der Dokumentation stehen. Bei „Erledigt“ steht, seit wann der Teil nutzbar ist oder wann er zuletzt auf Android-Stand gebracht wurde.

| Phase | Ergebnis | Erledigt | Dokumentation |
|---|---|---|---|
| 1 | Startet vom internen Speicher, SSH über USB | 2026-10-12 | [Spec](docs/superpowers/specs/2026-10-12-pixel6-pmos-phase1-design.md), [Plan](docs/superpowers/plans/2026-10-12-pixel6-pmos-phase1.md) |
| 2 | Phosh-Oberfläche, Touch, deutsche Tastatur | 2026-10-12 | [Spec](docs/superpowers/specs/2026-10-12-pixel6-phase2-phosh-touch-design.md), [Plan](docs/superpowers/plans/2026-10-12-pixel6-phase2-phosh-touch.md) |
| 3 | Laden, Ladestand, sauberes Ausschalten | 2026-10-12 | [Spec](docs/superpowers/specs/2026-10-12-pixel6-phase3-akku-laden-design.md), [Plan](docs/superpowers/plans/2026-10-12-pixel6-phase3-akku-laden.md) |
| 3 | Akkumodell wie Android: richtiger Ladestand, Alterung und Ladezyklen | 2026-12-14 | [Plan und Ergebnis](docs/e/2026-12-14-akkumodell-portierungsplan.md) |
| 4 | GPU-Beschleunigung (Mali-G78), seit November bis 848 MHz | 2026-10-13 | [Spec](docs/superpowers/specs/2026-10-12-pixel6-phase4-gpu-design.md) |
| 5a | Eigener Displaytreiber mit Helligkeit, Panel geht wirklich aus | 2026-10-13 | [Spec](docs/superpowers/specs/2026-10-13-pixel6-phase5a-display-treiber-design.md), [Ledger](docs/phase5/2026-10-13-phase5a-ledger.md) |
| 5b, 5c | Displayschnittstelle und Displaycontroller selbst gestartet und gestoppt | 2026-10-13 | [Ledger 5b](docs/phase5/2026-10-13-phase5b-ledger.md), [Ledger 5c](docs/phase5/2026-10-13-phase5c-ledger.md) |
| 5d | Ungenutzte Chipteile und das Display im Aus-Zustand stromlos | 2026-10-14 | [Spec](docs/superpowers/specs/2026-10-13-pixel6-phase5d-energiedomaenen-design.md), [Ledger](docs/phase5/2026-10-13-phase5d-ledger.md) |
| 5d | Display schläft auch bei stehendem Bild (Hibernation) | 2026-12-13 | [Plan](docs/phase5/2026-11-25-decon-hibernation-plan.md) |
| 5e.1 | 90 Hz, im Leerlauf abgesenkt | 2026-12-14 | [Plan und Ergebnis](docs/phase5/2026-12-14-5e1-90hz-portierungsplan.md) |
| 5e.3 | Speicherumsetzung (SysMMU) der Anzeige | 2026-12-14 | [Plan und Ergebnis](docs/phase5/2026-12-13-5e3-sysmmu-portierungsplan.md) |
| C.1, C.2 | WLAN mit Googles Treiber, verbindet sich beim Start selbst | 2026-10-14 | [Ledger PCIe](docs/wlan/2026-10-14-c1-ledger.md), [Ledger WLAN](docs/wlan/2026-10-14-c2-ledger.md) |
| C.2 | Datenverbindung zum WLAN-Chip ruht im Leerlauf wie unter Android | 2026-11-24 | [Plan und Ergebnis](docs/wlan/2026-11-24-pcie-l1ss-portierungsplan.md) |
| C.3 | Bluetooth, Kopplung geprüft | 2026-10-14 | [Ledger](docs/bt/2026-10-14-c3-ledger.md) |
| G | GPS mit Hilfsdaten aus dem Netz (SUPL), startet bei Bedarf | 2026-10-16 | [Spec](docs/superpowers/specs/2026-10-15-pixel6-g3-gps-dauerbetrieb-design.md), [SUPL](docs/gps/2026-10-16-supl-spike.md) |
| S.1 | Schlafen und Aufwachen, WLAN bleibt verbunden und weckt | 2026-10-17 | [Ledger S.1](docs/suspend/2026-10-16-s1-ledger.md), [Ledger WLAN im Schlaf](docs/suspend/2026-10-17-s1b-ledger.md) |
| S.2 | Tiefschlaf als Vorgabe, im Alltag 11,9 mA (Android rechnerisch 11 bis 12 mA ohne Modem) | 2026-12-02 | [Vergleich mit Android](docs/suspend/2026-11-25-android-bezugswert-schlafstrom.md), [Verlauf](docs/suspend/2026-11-11-s2-3-naechste-schritte.md) |
| S.2 | USB-Teil des Chips ohne Kabel stromlos | 2026-11-23 | [Plan und Ergebnis](docs/suspend/2026-11-21-hsi0-portierungsplan.md) |
| S.2 | Wach mit ausgeschaltetem Display unter Phosh 54 bis 58 mA statt 109 bis 119 mA | 2026-12-02 | [Zerlegung nach Verbrauchern](docs/suspend/2026-11-25-odpm-wach-zerlegung.md) |
| E.1 | Vibration für Benachrichtigungen (feedbackd) | 2026-10-19 | [Bericht](docs/e/2026-10-18-e-spike.md), [Verlauf](docs/status.md#haptik-und-audio-e1-e2) |
| E.2 | Lautsprecher mit Werkskalibrierung wie Android | 2026-12-15 | [AoC-Plan](docs/e/2026-10-19-e2-aoc-treiber-plan.md), [Kalibrierung](docs/e/2026-12-15-mikrofon-plan.md) |
| E.2b | Mikrofon mit allen drei Mikrofonen wie Android | 2026-12-15 | [Plan und Ergebnis](docs/e/2026-12-15-mikrofon-plan.md) |
| E.5 | Taschenlampe, Helligkeit wie Android | 2026-11-13 | [Bericht](docs/e/2026-11-13-taschenlampe-rea.md) |
| E.4 | Alle 37 Sensoren werden beim Start geladen, Bildschirmdrehung | 2026-12-16 | [Protokoll, Dienst und Messwerte](docs/e/2026-12-15-sensoren-usf-protokoll.md) |
| E.4 | Automatische Helligkeit mit Androids Kurve, noch ohne Sonnenmodus | 2026-12-16 | [Werte, Umsetzung und Abweichungen](docs/e/2026-12-16-automatische-helligkeit.md) |
| T | Temperaturregelung wie Android | 2026-11-13 | [Bericht](docs/e/2026-11-13-thermal-rea.md) |
| – | Speichertakt nach Bedarf | 2026-11-12 | [Stand](docs/mif/2026-11-11-mif-regler-stand.md) |
| K.1 bis K.4 | Frontkamera in der Kamera-App Snapshot | 2026-10-20 | [Ledger K.2](docs/kamera/2026-10-20-k2-ledger.md), [Ledger K.4](docs/kamera/2026-10-20-k4-ledger.md) |
| K.5 | Bildqualität: Androids Farben, Belichtung und Tonwerte, Entrauschen | 2026-10-25 | [Ledger](docs/kamera/2026-10-24-k5a-ledger.md), [Entrauschen](docs/kamera/k5d/2026-10-25-k5d-ledger.md) |
| K.6 | Ultraweitwinkel und Hauptkamera, Autofokus in etwa 0,4 s | 2026-10-25 | [Ledger](docs/kamera/k6/2026-10-25-k6-ledger.md) |
| B | Plasma Mobile neben Phosh, Zurück-Geste wie Android | 2026-12-14 | [Zurück-Geste](docs/bedienung/2026-12-14-zurueck-geste.md) |
| M.0–M.2 | Modemdaten gesichert, Modem eingeschaltet, Firmware geladen, erste Antwort auf AT-Befehle | 2026-12-16 | [Beschreibung und Startanleitung](docs/telefonie/2026-12-16-modem-start.md) |
| M.3 | Anmeldung im Telekom-Netz über LTE mit einer eSIM, mobiles Internet, SMS über 2G (alles von Hand) | 2026-12-16 | [Beschreibung](docs/telefonie/2026-12-16-modem-start.md#m3--netzanmeldung), [SIT-Protokoll](docs/telefonie/2026-12-16-sit-protokoll.md) |
| M.4 | Modem startet mit dem Handy, Anzeige in der Oberfläche, SMS in „Unterhaltungen“, Wechsel zwischen WLAN und Mobilfunk | 2026-12-16 | [Beschreibung](docs/telefonie/2026-12-16-modem-dienst.md) |

## Dokumentation

| Datei | Inhalt |
|---|---|
| [docs/status.md](docs/status.md) | Verlauf mit Befunden, Ursachen und Kernelversionen |
| [docs/offene-tests.md](docs/offene-tests.md) | Checkliste der Tests am Gerät |
| [logbuch.md](logbuch.md) | Jeder Versuch am Gerät |
| [CLAUDE.md](CLAUDE.md) | Aktueller Gerätestand, Fakten, Stolperfallen, Notschalter und Arbeitsregeln |
| [docs/superpowers/](docs/superpowers/) | Specs und Pläne der einzelnen Phasen |
| [docs/vorarbeit/](docs/vorarbeit/) | Analysen zu noch offenen Themen |
| [patches/pmaports/](patches/pmaports/) | Alle Änderungen an postmarketOS als Patches |
| [.claude/skills/](.claude/skills/) | Anleitungen zum Flashen, für SSH, für die Oberfläche und für den Rückweg zu Android |

Diese Seite ist die Roadmap. Ist etwas fertig, wandert es aus „Was zu tun ist“ mit Datum und Link in die Tabelle „Was erledigt ist“.
