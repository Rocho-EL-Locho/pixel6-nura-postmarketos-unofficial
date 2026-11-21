# S.2.3 Schlafstrom „deep“ – wie es weitergeht

## Stand 2026-11-21 20:15 (aktuell)
- **MIF schaltet im deep auch mit laufendem AoC ab (r222 + Gerät r26): 72 mA.** Kette: EH aus (r219), USF-Registry-Marke (Dienst `oriole-aoc-registry`), Androids Kanaltreiber mit Schlafmeldung an USF (r221). Weiter nach `docs/suspend/2026-11-21-android-kernel-bestandsaufnahme.md` (Reihenfolge dort): echte USF-Registry, PMIC-Schlafsteuerung, HSI0-Domäne, `lpm_init` dauerhaft, PDN-Pins, Früh-Aufwach-Erkennung. Die Punkte unter „14:30“ sind damit überholt.

## Stand 2026-11-21 14:30
- **Ursache des Resets „deep ohne AoC“ gefunden und behoben (Kernel r219):** die Energiedomäne EH blieb an und hielt Block CORE in der MIF-Abschaltung der Firmware wach. Ab r219 verwaltet der Kernel `pd_eh`, genpd schaltet sie ab. Ohne AoC schläft deep jetzt mit abgeschaltetem MIF (78 mA gegen 126–132 mA) und wacht auf. Einzelheiten: REA-Bericht Nachtrag 6–9.
- **r220 (15:50):** Sensor-Versorgung am AoC wie Android; REA: App 1 = USF, App 3 = CHRE, App 29 = APM-Mailbox (`CMD_AP_STATE_TRANSITION` ID 213 bzw. Mailbox-Automat). Stimmen 1 und 3 bleiben trotzdem stehen; deep ohne AoC mit WLAN-Funk aus 66 mA.
- **Nächste Schritte:** (1) AoC: warum halten USF (App 1) und CHRE (App 3) das MIF ohne Gegenstelle auf dem AP, was gibt sie unter Android frei (von Hand per `mif -i N down` entziehen lässt die Firmware in der AoC-Behandlung abstürzen – kein gültiger Weg); (2) HSI0 wie Android abschalten, wenn kein USB verbunden ist; (3) Reststrom 78 mA zerlegen (Messung ohne Kabel, WLAN aus); (4) CIS-Dummykanäle von CMU_TOP in den Takttreiber.
- Werkzeuge: `scripts/fship.py clear` vor jedem Versuch, danach `scripts/bldr-log.py alles` (`[ACPM_LOG]`), `scripts/acpm-absturz.py`.

## Übergabe 2026-11-14 12:00 (Baurechner → zuhause)

**Dieser Abschnitt ist der aktuelle Stand; alles darunter ist der Stand vom 2026-11-11 und nur noch als Verlauf zu lesen.**

### Handy (zuletzt gesehen 11:20, danach vom Baurechner abgezogen)
- Kernel **r216** geflasht und als Paket installiert, normal gestartet (letzter Reset ≈ 11:10 durch einen deep-Versuch). Nichts dauerhaft verändert.
- `oriole-audio` aktiv (nicht maskiert), AoC läuft, WLAN verbunden, `power_allocator`, Schalter `gs101_deep` aus, kein Drop-in in `/run/systemd/sleep.conf.d`, PMU-Register 0x810 = 0.
- Diagnosemodule sind nicht geladen (nicht dauerhaft). Sie liegen passend zu r216 in `~/kt/` auf dem Handy: `slcipc.ko`, `aoc_control_dev.ko`, `aoc_char_dev.ko`, `pmubit.ko`, dazu `acpm-flexpmu.py`, `acpm-sram.py`, `aoc-debug.py`, `bldr-log.py`, `deep-ohne-aoc.sh`, `deep-kabel-ab.sh`, `tdm-mess.sh`, `lader.py`.
- TDM-Pfad `TDM_0_RX Mixer EP1` steht auf an (Vorgabe von `oriole-audio`) – der Stromfund ist **noch nicht eingebaut**.

### Rechner
- Hauptrepo: alles committet und gepusht (`main`). pmaports `local/e2-aoc` (`4464ffc952`, Kernel r216, Gerät r25) sauber, Patches bis `0171` exportiert. Kernel-Worktree `linux-k4` Zweig `haupt-r193` sauber.
- Nur auf dem Baurechner (gitignored): `quellen/` (u. a. `gm-aoc` = Googles `kernel/google-modules/aoc`, Zweig `android17-6.18-gs101`, `c276754`; `soc/gs`; `acpm-fw/` mit `acpm-sram.bin`, `acpm-dekomp.c`, `fw.elf`), `stock/` (Abbilder `haupt-r216/`, `fw-aoc/aoc.bin`), Bauausgabe `linux-out-r188`. Von zuhause über `user@192.0.2.1` (Gedächtnis „Baurechner von zuhause“).
- Modulbau: in `linux-k4` `bash -c 'make ARCH=arm64 LLVM=1 LOCALVERSION= KBUILD_MODPOST_WARN=1 O=../linux-out-r188 M=$PWD/../tools/<name> modules'`.
- Handy-sudo: per `sudo -S`, PIN beim Nutzer erfragen (steht bewusst nirgends).

### Was am 2026-11-14 herauskam (Einzelheiten: Logbuch 09:20–11:20, REA-Bericht Nachträge 3–5)
1. **USB ist nicht die Ursache:** deep ohne AoC bei abgezogenem Kabel setzt genauso zurück (`scripts/deep-kabel-ab.sh`).
2. **`exynos-dwc3` abhängen und/oder PCIe `aus` + `chip-aus` vor dem Schlaf lässt das Handy hängen** (auch mit AoC) – nicht tun. Welches von beiden, ist ungeprüft.
3. **SLC-Schnittstelle der Firmware geprüft, kein Hebel** (`tools/slcipc`, ACPM-Kanal 10: `PT_VERSION` 0xd005, `PT_ENABLE` 0xd001, `PT_DISABLE` 0xd002, `PT_MUTATE` 0xd004). Android schickt beim Start nur `PT_VERSION`.
4. **AoC-Werkzeuge:** Androids `aoc_control_dev.c`/`aoc_char_dev.c` bauen unverändert als Module (`tools/aocctl`, `tools/aocchar`). Statistik unter `/sys/devices/platform/19000000.aoc/control/`, Debug-Shell der AoC-Firmware über `/dev/acd-debug` (`scripts/aoc-debug.py <befehl>`, z. B. `mif votes`, `dbg power`, `sys stats`).
5. **Wer MIF hält:** App 1, App 3, App 29 im AoC. `ap_sleep_notify entering` nimmt App 29 zurück, `mif -i 1 down` und `mif -i 3 down` die beiden anderen → der AoC gibt MIF frei (`mif_req_master` 0x3 → 0x1).
6. **deep mit laufendem AoC und freigegebenem MIF setzt genauso zurück** (2×). Das Problem ist also die MIF-Abschaltung selbst, nicht der fehlende AoC.
7. **Reset-Grund:** Bootloader-Protokoll (`scripts/bldr-log.py`, Bereich `bldr-log-reserved@fd800000`) meldet `RST_STAT: 0x4 - APM_CPU_WDTRESET`. ACPM-Register und „ACPM Additional Info“ sind leer – vermutlich, weil der Debug-Kern (DBGC, Android `exynos-adv-tracer`/debug-snapshot, `dss-log-reserved@fd3f0000`) bei uns nicht eingerichtet ist.
8. **Stromfund:** `oriole-audio` lässt `TDM_0_RX Mixer EP1` dauernd an → s2idle **192 mA** gegen **174 mA** mit Pfad aus (je 10 min, `scripts/tdm-mess.sh`).

### Nachtrag 2026-11-21: Schritt 1 umgesetzt (Kernel r217, geflasht)
- Nicht im Gerätepaket, sondern im Treiber: Der Mixer-Regler ist zugleich DAPM-Route, ohne ihn lässt sich das PCM nicht öffnen; PulseAudio nimmt Routen beim Suspend der Senke nicht zurück, ein alsa-lib-`hooks`-PCM kommt zu spät. `aoc_alsa_path.c` bindet gewöhnliche Wiedergabepfade jetzt in `be_prepare` und löst sie in `be_shutdown` (Patch 0110). `oriole-audio` bleibt unverändert (Regler an).
- Geprüft: TDM-Zähler steht im Leerlauf, läuft während der Wiedergabe, `unbind` 5–6 s nach dem Ende; HF-Kern des AoC aus.
- Strom s2idle (je 10 min, Akku 6–10 %): r217 2× 31 mAh = 186 mA (SICD +359, +10); Gegenprobe mit Regler aus 39 mAh = 234 mA (Ausreißer, Ursache offen – evtl. Gauge bei niedrigem Ladestand oder PulseAudio ohne nutzbares Profil). Der Gewinn von 18 mA vom 14.11. ist damit **nicht** bestätigt; längerer A/B-Lauf bei vollerem Akku offen (altes Modul aus dem r216-Paket lässt sich auf r217 zum Vergleich laden, gleiche vermagic).
- Offen: Höreindruck des Nutzers.

### Nächste Schritte, in dieser Reihenfolge
1. **TDM-Pfad im Gerätepaket** (r26): wie Android nur während der Wiedergabe an, mindestens im Schlaf-Hook `oriole-s2idle` aus/an. Danach Ton prüfen (Nutzer) und s2idle nachmessen. Bringt sofort ~18 mA.
2. **Debug-Kern wie Android einrichten** (DBGC/debug-snapshot per REA von `exynos-adv-tracer`, `debug-snapshot` in `quellen/soc/gs` und dem Android-DT), damit der Bootloader nach dem Watchdog-Reset ACPM-Register und FlexPMU-Zustand (`CUR_SEQ`, `STATES_MIF`) ausgibt = Absturzstelle.
3. Nebenkandidat: Gates in CMU_TOP/BUS0/CORE gegen Android vergleichen.
4. App 1/3 im AoC benennen und klären, was sie unter Android zurücknimmt – erst nötig, wenn die MIF-Abschaltung überlebt.
5. Niedrig: trennen, ob `exynos-dwc3`-unbind oder PCIe `chip-aus` den Schlaf hängen lässt.

Offen beim Nutzer (siehe `docs/offene-tests.md`): Wecken aus deep per Power-Taste, Nachtlauf im Akkubetrieb, Entscheidung deep als Vorgabe, glmark2, Alltagstest r216.

**Weiter gilt:** nie ins APM-SRAM schreiben, `MIF_en` nicht auf 0 setzen, kein direktes `rtcwake -m mem`, vor deep-Tests `sync`, keine offene SSH-Sitzung während des Schlafs.

---

# Stand 2026-11-11 20:30 (Verlauf)

Ausgangslage: Kernel **r188** (pmaports `0be8ce050d`, Kernel-Zweig linux-k4 `s2-3-deep`, Abbilder `stock/s2-r188/` auf dem Baurechner) schläft mit `exynos_pmu.gs101_deep=1` wirklich tief und wacht per RTC wieder auf. Gemessen 126 mA gegen 204 mA im s2idle. Geflasht und installiert ist **r180**; r188 lief nur im RAM. Verlauf: `logbuch.md` 2026-11-11 14:20–17:50, Zusammenfassung `docs/status.md` (S.2.3).

## So startet ein Testlauf
1. Kernelpaket r188 aufs Handy (`apk add --no-network --allow-untrusted`), `/boot/boot.img` + `vendor_boot.img` holen und mit `stock/s2-r188/` vergleichen, `reboot bootloader`, `fastboot stage vendor_boot.img && fastboot boot boot.img` (Skill `oriole-flash`, Punkt 9).
2. Auf dem Handy als root:
   - `mkdir -p /run/systemd/sleep.conf.d; printf '[Sleep]\nMemorySleepMode=deep\n' > /run/systemd/sleep.conf.d/99-deep-test.conf`
   - `echo 1 > /sys/module/exynos_pmu/parameters/gs101_deep`
   - `systemd-run --on-active=2 /var/tmp/deep-leiter.sh none` (ein Schlaf mit RTC-Wecker 25 s; Skript = `scripts/deep-leiter.sh`, Protokoll `/var/tmp/deep-leiter.log`)
3. Nach den Tests: Kernelpaket **r180** zurückspielen (sonst passen Module und geflashter Kernel nicht zusammen) oder nach Freigabe flashen.

Hinweise: Tests immer über `systemctl suspend` (Hook), nie direktes `rtcwake -m mem`. Scheitert `mem`, weicht systemd auf s2idle aus; ein dann abgelaufener RTC-Wecker weckt nicht mehr → Power-Taste. Hängt das Handy wirklich: Power + Leiser → Fastboot → RAM-Boot.

## Reihenfolge der nächsten Schritte

### 1. Reset bei `cam -c 3` (GN1) nach einem deep-Versuch
- Befund: frisch gestartet liefern alle drei Kameras Bilder; nach einem **abgelehnten** deep-Versuch (`gs101_deep=0`: Geräte-Suspend bis noirq, Kerne 1–7 per Hotplug aus/an, syscore-Abbruch) liefern Kamera 1/2 Bilder, Kamera 3 setzt das Handy hart zurück (2× reproduziert).
- Eingrenzen, was vom deep-Pfad es auslöst – jeweils danach `cam -c 3 --capture=10`:
  1. nur CPU-Hotplug im Betrieb (`echo 0/1 > /sys/devices/system/cpu/cpuN/online` für 1–7) → trifft es den CPD-Hinweis (Patch 0091)?
  2. `pm_test=devices`, `platform`, `processors`, `core` mit `mem_sleep=deep` → ab welcher Stufe?
  3. derselbe Ablauf auf r180/r181 (ohne Patches 0090–0093), soweit möglich (dort setzt `core` ohnehin zurück) → Regression oder alt?
- Kandidaten: Zustand der Kamera-Domänen/CAM-Bustakte nach dem noirq-Durchlauf im deep-Zweig (genpd, `pm_genpd_summary` zeigte 16× `off-0`), CPD-Hinweis der Kerne, Analogfilter der EINT-Bänke (`gs101_pinctrl_suspend` bei deep).
- Mit dem Diagnose-Kernel (`s2-deep-diag`, Busfehler protokollieren) prüfen, ob es ein Abort ist. **Diagnose-Kernel nie flashen.**

### 2. Warum zieht deep noch 126 mA?
**Stand 2026-11-11 19:35 (Logbuch 18:40–19:35): Ursache eingegrenzt – MIF schaltet nie ab.**
- ACPM-Zähler sind lesbar: `scripts/acpm-flexpmu.py` (`kurz`, `stats`, `puffer`), läuft auf jedem Kernel. Ergebnis: SoC geht im SLEEP und im SICD aus, **MIF nie** (`sleep_mif`/`sicd_mif` = 0).
- **Der AoC fordert MIF beim Start einmal an und gibt es nie frei** (`mif_req AOC`). Ohne AoC (Dienst `oriole-audio` maskiert) spart s2idle ~25 mA (179 statt 204 mA), MIF bleibt im SICD trotzdem an (ein Anforderer `0x1` übrig, unbekannt).
- **deep ohne AoC setzt beim Eintritt sofort zurück**, mit AoC läuft es (dann „SoC aus, MIF an“ = 126 mA). Ebenso tötet `MIF_en` = 0 (`acpm-flexpmu.py mif-immer-an 0`) das laufende System – **nicht benutzen**. Schluss: Unser Kernel überlebt eine echte MIF-Abschaltung noch nicht.
- Schon ausgeschlossen als alleinige Ursache: `TCXO_DURATION` (PMU 0x3CC8, bei uns 0, Android 0x66c) und `SYSREG_MIF0–3` `DRCG_EN`/`MEMCLK` aus `pmucal_lpm_init` (Diagnosemodul `tools/mifinit`). `HSI0_TCXO` ist kein Kandidat (Android ruft es nur nach `pmucal_tcxo_demand(false)`, das niemand aufruft).

**Erledigt ohne Treffer (Logbuch 19:35–19:50):**
- Vollständiges `pmucal_lpm_init` für alle immer eingeschalteten Blöcke (Modul `tools/mifinit`, `was=127`; 51 Abweichungen gefunden und gesetzt) → deep ohne AoC setzt weiter zurück.
- PMIC: `PCTRLSEL` und Freigabemodi entsprechen dem Bootloader und Androids Regler-DT; keine falsch gesteuerte Schiene gefunden.

**REA der ACPM-Firmware (Logbuch 19:55–20:20, Bericht `2026-11-11-s2-3-acpm-rea.md`):** MIF-Abschaltlogik verstanden (`MIF_en` = Abschaltung erlaubt; AP/AoC als Anforderer; Folgen SLC-Schritt → `dramini` → `SMC_SLEEP_DOWN` → `MIF_SLEEP_DOWN`; abgelaufene Wartezeit = absichtlicher Absturz = unser Reset). Welche Wartestelle abläuft, ist nach dem Reset nicht zu sehen (Schrittmarke gelöscht, Protokollring überschrieben).

Nächste Schritte dazu, in dieser Reihenfolge (Einzelheiten im Bericht, Abschnitt „Was offen bleibt“):
1. ~~MIF/INT über ACPM-DVFS wie Android setzen~~ – erledigt 20:23 ohne Treffer für den Reset (421 MHz ist Androids Suspend-Stufe; INT 100 MHz ändert nichts). **Dafür großer Leistungsfund:** MIF folgt bei uns nur der GPU; mit 3172 MHz läuft speicherlastige CPU-Arbeit 4–5,6× schneller → eigene Aufgabe „MIF an CPU-Last koppeln“ (Bericht `2026-11-11-s2-3-acpm-rea.md`).
2. **Zeitgrenzen-Schalter der Firmware** (kein Absturz beim Ablaufen, Stelle wird protokolliert) – erst Adresse/Bedeutung aus dem Dekompilat sichern.
3. **SLC-Treiber** (`slc_acpm`/`pt`) und Modus `SLEEP_SLCMON`/`SLEEP_HSI1ON` prüfen.
4. **AoC dazu bringen, MIF freizugeben:** Androids `aoc_control_dev.c` (bei uns nicht portiert) meldet dem AoC den Schlaf (`CMD_AP_STATE_TRANSITION`, DT `notify-on-state-transition`) und liefert Statistik (`mif_up`, `monitor_mode`); dazu fehlen Androids Dienste, die Sensoren/Audio im AoC in den Leerlauf schicken. Erst sinnvoll, wenn 1–3 gelöst sind – vorher schützt der AoC den deep-Schlaf vor dem Reset. Bis dahin ist „AoC aus im Schlaf“ für s2idle eine mögliche Sparmaßnahme (~25 mA), kostet aber den Neustart der Audio-Kette.
5. **Messung ohne USB-Kabel** (Nachtmethode über den Ladungszähler, `docs/suspend/2026-10-17-s2-messungen.md`), damit USB/Lader als Verbraucher ausscheiden. Kurzmessung am Kabel: `scripts/s2-3-mess.sh` bzw. `scripts/deep-probe.sh` (brauchen die aktuelle `tools/lader/lader.py` als `/var/tmp/lader.py`).

### 3. Funktion nach echtem deep
- Wecken per Power-Taste und per WLAN-Daten (ntfy) – bisher nur RTC geprüft.
- Kamera (alle drei), Bluetooth, GPS, Audio/AoC, Haptik, Display an/aus nach dem Aufwachen.
- `panfrost … gpu sched timeout` einmal nach dem Aufwachen (G3D-Zustand nach dem Stromverlust).
- `khugepaged` verweigerte einmal das Einfrieren (20 s) – beobachten.
- Dauertest (Schleife mit vielen deep-Zyklen) analog `scripts/aufwach-loop.sh`.

### 4. Erst danach
- Gerätepaket: `MemorySleepMode` auf deep, `exynos_pmu.gs101_deep=1` per modprobe.d, Notschalter dokumentieren.
- Flashen (nur mit Freigabe), Nachttest, Roadmap/Status nachziehen.

## Was r188 gegenüber r180 enthält
- `0090` `gs101-sleep.c`: Weckquellen, `CPU_INFORM` = 4, `save_sleep`/`enter_sleep`/`exit_sleep` aus Androids Tabelle; Schalter `gs101_deep` (Vorgabe aus), Diagnose `gs101_deep_probe` und Zähler; syscore-Sichern des Samsung-Takttreibers auf gs101 aus.
- `0091` CPD-Hinweis, wenn der letzte Kern eines Clusters per Hotplug ausgeht.
- `0092` UFS: IOCC und `HCI_IOP_ACG_DISABLE` beim Resume.
- `0093` Pin-Register vor `exit_sleep` zurückschreiben.
- Config: `CONFIG_PM_DEBUG`, `CONFIG_PM_ADVANCED_DEBUG` (`/sys/power/pm_test`).
