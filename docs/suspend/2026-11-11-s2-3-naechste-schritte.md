# S.2.3 Schlafstrom „deep“ – wie es weitergeht (Stand 2026-11-11 19:35)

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

Nächste Schritte dazu, in dieser Reihenfolge:
1. **REA der ACPM-Firmware** (Plugin `flexpmu`, Version `15681480-83817e6`, aus `stock/oriole-cp3a.261005.002.a1/bootloader-oriole-slider-17.0-15681480.img`; Ghidra-CLI auf dem Baurechner): Was tut die Folge `SMC_SLEEP_DOWN`/`MIF_SLEEP_DOWN` (Androids `mif_sequencer`/`slc_sequencer`), welche Vorbedingung fehlt bei uns, was bedeuten `MIF_en` und das Anforderer-Bit 0, wann wählt die Firmware `SLEEP_SLCMON`.
2. **ACPM-Protokoll auslesen:** Der Ringpuffer der Firmware liegt im SRAM (`initdata`: `log_data`, `log_buf_rear/front`, Androids `acpm_ipc.c`). Mit laufendem AoC nach einem deep-Schlaf lesen (dort überlebt das System) – zeigt die Abschaltfolge bis zu der Stelle, an der der AoC MIF hält. Der Modus `log` ist in `scripts/acpm-flexpmu.py` vorhanden, aber **ungeprüft**: beim ersten Lauf (19:45) blieb das Handy stehen, zeitgleich mit „Display aus“ – erst die Gegenprobe machen (Display nicht wechseln, Ausgabe mit `sync`, Ping-Wächter, Nutzer am Handy).
3. **Android-Dienste/Treiber, die bei uns fehlen und mit der Firmware reden:** `slc_acpm`/`pt` (SLC-Partitionen), ACPM-DVFS-Initialisierung der Domäne MIF (`exynos_acpm_set_init_freq`, Spannungs-Margen) – prüfen, ob die Firmware ohne sie beim Wiederanlauf von MIF/SLC scheitert.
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
