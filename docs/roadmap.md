# Roadmap – Pixel 6 (google-oriole) mit postmarketOS als Alltagshandy

Stand: 2026-10-12 (nach Phase 2)

## Langfristiges Ziel
In einigen Monaten bis etwa einem Jahr ist das Pixel 6 mit postmarketOS (Nura) das **nutzbare Alltagshandy** des Nutzers. Der Weg dorthin besteht aus vielen einzelnen Phasen; jede Phase hat ein klares, auf dem Gerät prüfbares Ergebnis und bekommt eigene Spec, eigenen Plan und eigene Umsetzung.

Rahmen: privates Projekt, nichts wird upstream eingereicht (postmarketOS verbietet KI-generierte Beiträge).

## Phasen und Teilprojekte

| Phase | Teilprojekt | Ausgangslage | Einschätzung | Status |
|---|---|---|---|---|
| 1 | Booten + SSH über USB | – | – | ✅ erledigt 2026-10-12 |
| 2 | **A – Grafische Oberfläche (Phosh) + Touch** | simpledrm 1080×2400, Touch `fts` | erledigt: Phosh, Touch exakt, PIN, Apps, Stevia-Tastatur, Deutsch; Software-Rendering „etwas zäh“ | ✅ erledigt 2026-10-12 |
| – | **B – Akku und Laden** (Ladestand, Laden, sicheres Abschalten) | nur `tcpm-source-psy` (USB-C), keine Akkuanzeige | mittel: Lade-/Fuel-Gauge-Treiber im Kernel prüfen/aktivieren | offen, **empfohlen als nächste Phase** (Akkuanzeige zeigt 0 %) |
| – | **C – WLAN/Bluetooth** (Broadcom am PCIe) | keine Schnittstelle, kein PCIe-Gerät | schwer: PCIe-Unterstützung gs101 nötig | offen |
| – | **D – Display richtig** (Helligkeit, Ein/Aus, später GPU) | keine `backlight`-Klasse, nur Framebuffer | schwer, Treiberarbeit | offen |
| – | **E – Audio, Kamera, Sensoren** | unbekannt | schwer bis sehr schwer | offen |
| – | **F – Telefonie/Mobilfunk** (Exynos-Modem) | – | sehr wahrscheinlich nicht machbar; Fernziel ohne Versprechen | offen |

## Abhängigkeiten
- Ohne **B** darf das Handy nicht unbeaufsichtigt ohne USB-Kabel laufen (Ladestand unbekannt).
- Ohne **D** gibt es keine Helligkeitsregelung; Phosh schaltet das Display im Leerlauf zwar ab (verifiziert Phase 2), ob das Panel dabei wirklich Strom spart, ist unbekannt.
- **C** ist Voraussetzung für Internet ohne Rechner und damit für echten Alltag.
- C, D, E erfordern voraussichtlich eigene Kernel-Arbeit (Treiber, Gerätebaum) – privat unproblematisch, aber zeitaufwendig.

## Pflege
Nach jeder abgeschlossenen Phase: Status hier aktualisieren, nächste Phase per Brainstorming auswählen.
