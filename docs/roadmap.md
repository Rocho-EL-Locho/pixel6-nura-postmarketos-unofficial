# Roadmap – Pixel 6 (google-oriole) mit postmarketOS als Alltagshandy

Stand: 2026-10-18 (nach S.2.2 – CPD/SICD im Schlaf; nächste Phase E)

## Langfristiges Ziel
In einigen Monaten bis etwa einem Jahr ist das Pixel 6 mit postmarketOS (Nura) das **nutzbare Alltagshandy** des Nutzers. Der Weg dorthin besteht aus vielen einzelnen Phasen; jede Phase hat ein klares, auf dem Gerät prüfbares Ergebnis und bekommt eigene Spec, eigenen Plan und eigene Umsetzung.

Rahmen: privates Projekt, nichts wird upstream eingereicht (postmarketOS verbietet KI-generierte Beiträge).

## Phasen und Teilprojekte

| Phase | Teilprojekt | Ausgangslage | Einschätzung | Status |
|---|---|---|---|---|
| 1 | Booten + SSH über USB | – | – | ✅ erledigt 2026-10-12 |
| 2 | **A – Grafische Oberfläche (Phosh) + Touch** | simpledrm 1080×2400, Touch `fts` | erledigt: Phosh, Touch exakt, PIN, Apps, Stevia-Tastatur, Deutsch; Software-Rendering „etwas zäh“ | ✅ erledigt 2026-10-12 |
| 3 | **B – Akku und Laden** (Ladestand, Laden, sicheres Abschalten) | nur `tcpm-source-psy` (USB-C), keine Akkuanzeige | erledigt: Kernel 7.3 (MAX77759 Fuel Gauge + Lader), `syscon-poweroff` → Gerät geht aus | ✅ erledigt 2026-10-12 |
| 4 | **D1 – GPU-Beschleunigung** (Mali-G78, panfrost + eigenes Mesa) | panfrost bricht ab: „GPU model not found 0x9202“ | erledigt: Kernel + Mesa-Fork, devfreq über ACPM, glmark2 488 | ✅ erledigt 2026-10-13 |
| – | **C – WLAN/Bluetooth** (BCM4389 C1 an PCIe1, BT per UART) | keine Schnittstelle, kein PCIe-Gerät | Spike 2026-10-14: **machbar** (MR !9368: WLAN auf Pixel 6a mit Android-PCIe-Treiber + bcmdhd4389); C.1 PCIe-Link ✅ (r32), **C.2 WLAN mit bcmdhd: nutzbar, r49 geflasht** (WPA2, Autoload, ~73–95 Mbit/s; offen: Belastungsproben/WPA3/802.1X/Strom, Review, Zufalls-MAC), **C.3 Bluetooth: nutzbar, r53 geflasht, 3 Mbaud** (BCM4389C1 über APM-UART, clk-gs101-APM-Korrektur, Fast Download; Kopplung ok; offen: A2DP/HID/BLE-Einzeltests, Strom, ggf. 4 Mbaud) – `docs/wlan/2026-10-14-wlan-spike.md`, `docs/wlan/2026-10-14-c2-ledger.md`, `docs/bt/2026-10-14-c3-ledger.md` | C.2 + C.3 nutzbar 2026-10-14 |
| 5a | **D – Display richtig: Kern + Panel** (gs101-drm, Panel S6E3FC3) | nur simpledrm, keine Helligkeit, Panel nie aus | erledigt: Bild ohne Kopie, Übertragung nur bei Änderung, Panel aus (243 statt 321 mA), Helligkeit, glmark2 668 | ✅ erledigt 2026-10-13 |
| 5b | D – DSIM/D-PHY selbst initialisieren (PLL aus) | Bootloader-Zustand übernommen | erledigt: eigener Stopp/Init bei Aus/An (PLL aus, PHY isoliert), Register nach Init = Bootloader-Dump, Display aus 237 mA (−6), Rettung nach DSI-Hänger; ULPS/Hibernation mit 5d | ✅ erledigt 2026-10-13 |
| 5c | D – DECON/DSC/DPP selbst initialisieren | Bootloader-Zustand übernommen | erledigt: Stopp + Software-Reset von DECON/DSC/DPP bei Aus, eigene Init bei An (Register = Bootloader-Dump), Display aus 233 mA, glmark2 853; Reset-Messung zeigt, welche Register erst ein Domänen-Aus löscht (5d-Kandidaten, Spec 5c 3.4) | ✅ erledigt 2026-10-13 |
| 5d.1 | D – ungenutzte Energiedomänen aus (Kamera ×9, TPU, G2D, MFC, BO) | Bootloader lässt alle Domänen an | erledigt: Linaro-pmdomain-Serie v8 (TZPC-SMC) + DT, 13 Domänen aus, **Display aus 201 statt 235 mA** | ✅ erledigt 2026-10-13 |
| 5d.2 | D – Anzeige stromlos: DPU/DISP bei Display aus | Treiber aus 5d.1, Init aller Blöcke seit 5c | erledigt: genpd + Runtime-PM (DECON/DPP/DSIM, CMU_DPU), CMU_DISP-Rückschreiben; S2MPU kein Hindernis; Domänen bei Display aus wirklich aus, ~20 Zyklen unter Last fehlerfrei; **Strom-Gewinn im Messrauschen** – Grundlage für Suspend | ✅ erledigt 2026-10-14 |
| – | **Suspend (s2idle/deep)** | Anzeige-Domänen schaltbar, Gerätepaket sperrt Suspend | mittel bis hoch: Spike 2026-10-16: beide hängen, alle Treiber überstehen `pm_test=devices`, Hänger in einem späten/noirq-Rückruf (Kandidaten im Bericht) – `docs/suspend/2026-10-16-suspend-spike.md` | **S.1 (s2idle) funktional erledigt 2026-10-17** (r67/r14 geflasht; Power weckt, Phosh-Leerlauf, Display; Strom nur −27 %: 203 vs. 278 mA) – WLAN im Schlaf aus (Hook); S.2 = C2/„deep“ für echte Ersparnis |
| S.1b | **WLAN im Schlaf** (Benachrichtigungen) | S.1 abgeschlossen | mittel: Android-Weg: Link im Schlaf aus (D3/L2), Chip versorgt und verbunden, weckt über die eigene Leitung `wl_host_wake` (gpa7-0, fehlt bei uns im DT, OOB im bcmdhd seit C.2 aus); NetworkManager `wake-on-wlan`; Firmware-Trap nach > 30 s D3 vermutlich wegen fehlender Weckleitung; Rückfall: periodisches Aufwachen per RTC – Spec `docs/superpowers/specs/2026-10-17-pixel6-s1b-wlan-im-schlaf-design.md` (Nutzer 2026-10-17: […]) | **in Arbeit:** verbunden durch den Schlaf, kein Trap, ntfy weckt (1–2 s), NM bleibt verbunden (r70/r17, RAM) |
| S.1c | **Schlafen im Alltag** (Display aus → Schlaf, dunkles Aufwachen) | S.1b | mittel: Akkutest S.1b ≈ 385 mA, weil nach jedem Wecken Display an + 15 min wach und GeoClue (beacondb.net) alle ~10 s weckte; gsd-Fork (kein Einschalten nach dem Aufwachen, Nachtlicht ohne GeoClue), Dienst `oriole-einschlafen` | **am Kabel erledigt 2026-10-17** (3/3 durchgeschlafen, dunkel, Power weckt); Akkutest 1: 27 von 31 min Schlaf, Ø 216 mA (vorher 385), Schlaf selbst 202 mA → S.2 |
| S.2 | **Schlafstrom senken** (209 mA im s2idle) | S.1c | hoch: CPU/Funk/Takt bringen nichts (Messungen 2026-10-17); Kandidaten GPU-Domäne G3D aus, SICD im s2idle, „deep“ per PSCI SYSTEM_SUSPEND (Android-Weg, Firmware-Blackbox) – `docs/suspend/2026-10-17-s2-*.md` | Vorarbeit erledigt; **S.2.1 GPU-Shader-Domäne: Schlaf −20 mA, geflasht r76 (2026-10-18)**; G3D-top (Stufe 2) verworfen; **S.2.2 CPD/SICD im s2idle: Schlaf ~159 mA (vorher ~189), Dauertest 30/30, WLAN/RTC/Power wecken – geflasht r78 + Gerät r21 (2026-10-18)**, Spec `docs/superpowers/specs/2026-10-18-pixel6-s2-2-cpd-sicd-design.md`; offen: Nachttest; nächster Hebel „deep“ (SYS_SLEEP, einstellige mA erwartet, ~28 h Bereitschaft bei 159 mA) – zurückgestellt zugunsten E |
| – | D – GPU-Domänen G3D/EMBEDDED_G3D per Runtime-PM; AOC, EH, HSI1 prüfen | in 5d.1 bewusst ausgelassen | mittel (EMBEDDED_G3D braucht PLL-Schritte in CMU_G3D) | EMBEDDED_G3D erledigt (S.2.1, r76), G3D-top erledigt (r195/r196, 2026-11-12: Androids `g3d_save` + TZPC-SMC); AOC, EH, HSI1 offen |
| 5e | D – 90 Hz, weitere Ebenen, ggf. SysMMU | – | mittel; geteilt in 5e.1 (90 Hz, wählbar, nahtlos), 5e.2 Ebenen, 5e.3 SysMMU – Vorarbeit `docs/phase5/2026-10-14-phase5e1-90hz-notizen.md` | offen (zurückgestellt zugunsten C) |
| – | **G – GPS** (BCM4775x an SPI5, Broadcom-`lhd`/`gpsd`) | kein Treiber, Userspace proprietär | G.1 Treiber `bcm47765` (r58), G.2 Ortung (LTO, Näherungsposition), **G.3 Alltag**: Paket `gnss-google-oriole`, Start bei Bedarf über GeoClue, Karten-App zeigt GPS, +23–35 mA nur während der Nutzung; **G.3b SUPL** (r4). Offen: Draußen-Test, SUPL-Zeitvergleich (`docs/offene-tests.md`) – `docs/superpowers/specs/2026-10-15-pixel6-g3-gps-dauerbetrieb-design.md`, `docs/gps/2026-10-16-supl-spike.md` | ✅ nutzbar 2026-10-16 |
| – | **E – Audio, Kamera, Sensoren** | unbekannt | Spike 2026-10-18 (`docs/e/2026-10-18-e-spike.md`): Audio-Datenpfad und alle Sensoren am AoC (DSP mit signierter Firmware, Start über GSA/Trusty – Monate, hohes Risiko); am AP: Vibration CS40L25A (antwortet), Taschenlampe LM3644, NFC, USB-C-Audio (nur DT `vbus-supply` fehlt); Fingerabdruck nicht machbar, Kamera sehr schwer | **Spike erledigt**; Vorschlag E.1 Vibration, E.2 USB-C-Audio (+ A2DP), E.3 Taschenlampe, E.4 AoC-Spike (gestaffelt) |
| – | **F – Telefonie/Mobilfunk** (Exynos-Modem) | – | sehr wahrscheinlich nicht machbar; Fernziel ohne Versprechen | offen |

## Abhängigkeiten
- Ohne **B** darf das Handy nicht unbeaufsichtigt ohne USB-Kabel laufen (Ladestand unbekannt).
- Ohne **D** gibt es keine Helligkeitsregelung; Phosh schaltet das Display im Leerlauf zwar ab (verifiziert Phase 2), ob das Panel dabei wirklich Strom spart, ist unbekannt.
- **C** ist Voraussetzung für Internet ohne Rechner und damit für echten Alltag.
- C, D, E erfordern voraussichtlich eigene Kernel-Arbeit (Treiber, Gerätebaum) – privat unproblematisch, aber zeitaufwendig.

## Pflege
Nach jeder abgeschlossenen Phase: Status hier aktualisieren, nächste Phase per Brainstorming auswählen.
