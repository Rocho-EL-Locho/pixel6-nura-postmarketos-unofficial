# Pixel 6 (google-oriole) – postmarketOS, privates Projekt

## Status
- Langfristziel: Alltagshandy in einigen Monaten bis ~1 Jahr – siehe **`docs/roadmap.md`**
- Phase 1 (Booten + SSH): ✅ abgeschlossen 2026-10-12
- Phase 2 (Phosh + Touch): ✅ abgeschlossen 2026-10-12 – Spec/Plan unter `docs/superpowers/`
- Phase 3 (Akku/Laden, Roadmap B): ✅ abgeschlossen 2026-10-12 – Ladestand, Laden, Ausschalten funktionieren (Kernel 7.3-r2). Paralleler Phase-3-Stand auf Branch `phase3` (Baurechner) noch nicht zusammengeführt.
- Phase 4 (GPU, Roadmap D1): ✅ abgeschlossen 2026-10-13 – Kernel **r11 geflasht**: Mali-G78 über panfrost + Mesa-Fork r101, AArch64-Seitentabellen, simpledrm-Cache-Pflege (keine Streifen/Blöcke), GPU-devfreq über ACPM (G3D 151–572 MHz, L2/MIF mitgezogen, Leerlauf = Ausgangstakte). glmark2 onscreen 488 (llvmpipe: 49). Nutzer: […]. Offen: >572 MHz erst mit Temperaturüberwachung, USB-Netz-Aussetzer bei großen Übertragungen.
- **Akku-Verbrauch (2026-10-13):** Kernel **r12** + Gerätepaket **r6 geflasht/installiert** (ohne `*_ignore_unused`, Gauge-Kapazität 4524 mAh – Bootloader setzt sie bei jedem Boot auf 3000 zurück, Patch korrigiert). Grundlast ohne Suspend ~313 mA (Panel ~76 mA, Rest Display-Controller/SoC). Offen: Suspend.
- **Phase 5a (Display-Treiber Kern + Panel): ✅ abgeschlossen 2026-10-13 – Kernel r18 geflasht.** `gs101-drm` (DECON0/DPP L0/DSIM0, Übernahme des Bootloader-Zustands) + Panel `panel-samsung-s6e3fc3` ersetzen simpledrm: Bild direkt aus CMA (keine Kopie), Übertragung nur bei Änderung (Stillstand 0 Bilder), Panel wirklich aus (Display aus **243 mA statt 321 mA**), Helligkeit 0–2047, glmark2 668. Spec/Plan: `docs/superpowers/specs|plans/2026-10-13-pixel6-phase5a-display-treiber*`. Kernel-Arbeitsbaum `linux/` (gitignored, eigenes Git, Tag `gs101-basis`), Export `scripts/export-gs101-display.sh` → Patches 0006–0008. **Nächste Phase: 5b** (DSIM/D-PHY selbst initialisieren, ULPS/PLL aus), danach 5c DECON/DSC/DPP, 5d Takte+Energiedomänen, 5e 90 Hz/Ebenen.
- **Phase 5b (DSIM/D-PHY selbst initialisieren): ✅ abgeschlossen 2026-10-13 – Kernel r22 geflasht (r21 + Review-Fixes: Rettung unter einem Sperrsatz, Stopp „best effort“).** Bei „Display aus“ stoppt `gs101-drm` DSIM0 + D-PHY selbst (HS-Takt, Lanes, PLL aus, PHY per PMU isoliert, TE-Pin aus), bei „an“ initialisiert er sie selbst (Abläufe als Daten in `gs101_dsim_seq.c`, KUnit gegen Bootloader-Dump); nach eigener Init gleichen alle Konfigurationsregister dem Dump. Display aus **237 mA** (r18 243), glmark2 857, 20 Zyklen unter Stress 0 Fehler, Rettung nach DSI-Hänger (`recover`). Spec/Plan/Ledger: `docs/superpowers/specs|plans/2026-10-13-pixel6-phase5b-dsim-dphy*`, `docs/phase5/2026-10-13-phase5b-ledger.md`. **Nächste Phase: 5c** (DECON/DSC/DPP selbst initialisieren); der große Stromanteil liegt bei 5d (Takte/Energiedomänen). Arbeitsweise: Code auf dem Laptop x1, KUnit/Build/Commit per SSH auf dem Baurechner (`ssh -i ~/.ssh/baurechner user@192.0.2.1`), Handy am Laptop (`ssh -i ~/.ssh/pixel6`).
- Baurechner seit 2026-10-13 wieder auf `main` (Laptop-Stand übernommen). pmaports hier: Branch `local/x1-akku` = alle Commits aus `patches/pmaports/` (36, Stand r22); Laptop: Branch `local/5b` (identisch). Builds in tmux-Session `pixel6-build` mit `pmbootstrap log`-Bereich. Suspend ist gesperrt (Gerätepaket r5), GPU-Tests trotzdem nur am Kabel.
- Rechner: Baurechner + Laptop `x1` (siehe `docs/laptop-setup.md`)
- Git-Branch: `main` (Branch `phase3` = alter paralleler Stand des Baurechners, nicht gemergt)

## Fakten
- Gerät: Google Pixel 6, Codename `google-oriole`, SoC Google Tensor gs101
- Gerätepaket: `pmaports/device/testing/device-google-oriole` (deviceinfo: fastboot, header_version 4 → boot.img + vendor_boot.img; deviceinfo sieht `flash_vbmeta` vor – NICHT benutzen, stattdessen vbmeta-noverify, siehe unten)
- `pmbootstrap flasher boot` nutzt bei header_version ≥ 3 `fastboot stage vendor_boot.img` + `fastboot boot boot.img` – `--cmdline` wirkt dabei NICHT; Kernel-Parameter über `kernel-cmdline.conf` im Gerätepaket setzen.
- Kernel: `linux-postmarketos-gs101` **7.3-r22** (geflasht 2026-10-13, Phase 5b inkl. Review-Fixes; lokale Patches 0001 panfrost G78/AArch64-PT, 0002 simpledrm-Cache-Pflege, 0003 DT GPU-Takte/OPP über ACPM, 0004 panfrost-devfreq gs101, 0005 Gauge-Kapazität, 0006 drm/gs101 inkl. 5b DSIM-Init/-Stopp, 0007 Panel S6E3FC3, 0008 DT Anzeige; Config `DRM_GS101=m`, `DRM_PANEL_SAMSUNG_S6E3FC3=m`) (`7.3.0-rc6-gs101`, Quelle https://gitlab.postmarketos.org/soc/tensor-exynos/linux `tensor-master` `e8f42849`, aus MR !9733) + lokale Config: `BATTERY_MAX17042=y`, `CHARGER_MAX77759=y`, `TYPEC_TCPCI_MAXIM=y`, `POWER_RESET_SYSCON_POWEROFF=y` (ohne Letzteres geht das Gerät beim Ausschalten nicht aus). Akku: power_supply `max170xx_battery`, Lader `max77759-charger`, USB-C `tcpm-source-psy-1-0025`.
- MR !9733 liegt zusätzlich als Branch `local/mr9733` vor; Rückweg auf 7.0.6: `local/oriole` vor den Kernel-Commits (Patches 0001–0005)
- Anzeige: **gs101-drm** (Connector `DSI-1`, 1080×2400@60, GPU-Puffer direkt aus CMA, `cma=128M` bei 0xf0800000), Backlight `/sys/class/backlight/s6e3fc3` 0–2047 (HBM gesperrt). Bildzähler ohne root: `/sys/bus/platform/devices/1c300000.display-controller/frame_count`; debugfs `gs101-drm/{decon,dpp,dsim}`; Modulparameter `gs101_drm.lp_cmds`. simpledrm nur noch Rückfall. **DSIM (5b):** Zustände `übernommen` (Boot) → `aus`/`an` (eigener Stopp/Init) bzw. `fehler`; debugfs (root) `gs101-drm/dsim` (Zustand, Inits/Stopps/Rettungen), `gs101-drm/dsim-regs` (alle DSIM/D-PHY-Register im Format von `docs/phase5/2026-10-13-regdump-2.txt`), `gs101-drm/recover` (`echo 1` = Aus/An-Rettung); Panel-Status `/sys/kernel/debug/dri/gs101-drm/DSI-1/panel/status`. Notschalter `gs101_drm.dsim_keep=1` (zur Laufzeit `/sys/module/gs101_drm/parameters/dsim_keep`, dauerhaft `/etc/modprobe.d/gs101-drm.conf` mit `options gs101_drm dsim_keep=1`) = Verhalten 5a. SYSREG_DISP (0x1C221000) per Regmap genutzt. **Notbremse:** `/etc/modprobe.d/gs101-drm-aus.conf` mit `blacklist gs101_drm` + `blacklist panel_samsung_s6e3fc3`, Neustart. Wichtig: DSIM sperrt Befehle nach TE-an bis zum ersten Bild (TE-an daher zuletzt). Kernel und Rootfs-Module müssen zusammenpassen (sonst kein Bild, Google-Logo bleibt). Touch: `fts` = `/dev/input/event1`, Koordinaten exakt 0–1079 × 0–2399, keine Kalibrierung nötig. Stevia-OSK: `mobi.phosh.osk scaling=[]` nötig (gschema-Override ab pkgrel 4)
- pmbootstrap 3.12.0, Kanal `systemd-edge` (systemd), UI **phosh** (Phase 1: console), Arbeitsverzeichnis `~/.local/var/pmbootstrap`, Config `~/.config/pmbootstrap_v3.cfg`
- Gerätebenutzer `user`, Hostname `pixel6`, SSH-Pubkeys aus `~/.ssh/*.pub` werden installiert
- pmaports-Klon: Branch `local/oriole` auf Basis `ec98dddc8d` (origin/main), 13 Commits (`patches/pmaports/`). Auf dem Baurechner heißt der Stand mit Kernel 7.3 `local/x1-akku` (dort `local/oriole` = alter 7.0.6-Stand).
- **Kernel bauen auf dem Baurechner** (24 Kerne, ~7 min + Quell-Download) statt auf dem Laptop (8 Kerne, 53 min). Fortschritt sichtbar machen: zweites tmux-Fenster mit `pmbootstrap log`.
- USB-Netz: Gerät 172.16.42.1, Host 172.16.42.2
- Handy: Seriennummer `SERIENNUMMER`, Bootloader **entsperrt**, Stock-Firmware Android 17 `CP3A.261005.002.A1` (Okt. 2026), Bootloader `slider-17.0-15681480`, Baseband `g5123b-145971-260721-B-15910359`, aktiver Slot `a`
- **Pflicht für jeden Boot von pmOS (auch RAM-Boot): `vbmeta_a` mit flags=3** – gilt nur, solange kein `flash-all.sh` lief; danach neu flashen (Skill `oriole-recovery` Schritt 4). Erzeugung/Prüfung: Skill `oriole-flash`. (Verifikation aus). Geflasht: `stock/vbmeta-noverify.img` (= Original-vbmeta, Byte an Offset 120–123 auf 3). Ohne das springt der Bootloader mit `enter-reason: reboot bootloader` zurück. `fastboot flash --disable-verification` ist in fastboot 37 kaputt („Failed to find AVB_MAGIC“).
- Slot a enthält jetzt: `boot_a` + `vendor_boot_a` = postmarketOS, `vbmeta_a` = vbmeta-noverify, `userdata` = pmOS-Rootfs. Android in Slot a ist damit überschrieben (Rückweg: flash-all.sh).
- `dtbo_a` ist gelöscht (`fastboot erase dtbo`); Android braucht es zurück: `fastboot flash dtbo stock/oriole-cp3a.261005.002.a1/dtbo.img`
- Rückweg: `stock/oriole-cp3a.261005.002.a1/flash-all.sh` (geprüft, einmal erfolgreich ausgeführt am 2026-10-12)
- Locale im Image: `en_US.UTF-8` (pmbootstrap 3.12.0 bricht bei `de_DE` mit console-UI ab – fehlende `/etc/profile.d/10locale-pmos.sh`)
- Debug-Shell: aktuell AUS (pmaports `928140b044` Revert + `f56eefd93e` pkgrel=2). Erneut einschalten NICHT per cherry-pick (Konflikt), sondern wie im Skill `oriole-flash` beschrieben.
- **Jedes `pmbootstrap install` erzeugt neue Partitions-UUIDs** → danach immer Rootfs UND Kernel zusammen flashen.
- Rootfs liegt auf `userdata` (Nura/postmarketOS edge). **UI: Phosh** (`pmbootstrap config ui phosh`, extra_packages `evtest,libinput-tools,mesa-utils`), Gerätepaket pkgrel 4 (phoc.ini scale 2.5, Stevia-Override). Gerät: Locale de_DE per `localectl` (nach Neuinstallation wiederholen). OS-Name in os-release: „Nura“.
- In den Fastboot-Modus aus laufendem pmOS: Nutzer führt `ssh -t user@172.16.42.1 sudo systemctl reboot --reboot-argument=bootloader` aus (sudo braucht Passwort); aus der Initramfs-Debug-Shell: Lautstärke-runter halten + `reboot -f`
- Phosh: phoc liest `/etc/phosh/phoc.ini` (falls vorhanden) statt `/usr/share/phosh/phoc.ini`; Skalierung `[output:Unknown-1] scale = 2.5` (simpledrm meldet falsche 285×635 mm) und `[output:DSI-1] scale = 2.5` (gs101-drm). Im Gerätepaket ab pkgrel 3 bzw. 7 (dazu `cma=128M`).
- **`/dev/mem` auf gs101:** PMU (0x1746xxxx, nur per SMC), SysMMU DPU0–2 (0x1C10_0000…) und CMU_DISP (0x1C20_0000) hängen das Gerät schon beim **Lesen** auf (Hard-Reset nötig). Lesbar: DECON, DECON_SUB, DSIM, D-PHY, DPU_DMA, DPP (`scripts/dpu-regdump.py`), außerdem SYSREG_DISP 0x1C221008 (Wert 0x00000001, Einzeltest 2026-10-13).
- Anzeige-Hardware (Bootloader-Zustand): DECON0 Command-Mode, HW-Trigger per TE (Bootloader 0x3070 maskiert, `soc-google-gs101`-Hook `00-enable-fb.sh` setzt 0x3061 = Dauerübertragung), Fenster 5 → DPP L0, Bild physisch 0xFAC00000 (SysMMU umgangen), DSC 2×540, DSIM0 4 Lanes HS-Befehle. Panel: Reset gpp24-1, VCI ldo22m, VDDI bucka (immer an), TE gpp0-3.
- Bekannte harmlose Fehler: `plymouth-start.service`, `systemd-firstboot.service` (console=null)

## Regeln
- NICHTS upstream einreichen (postmarketOS verbietet KI-generierte Beiträge). Will der Nutzer beitragen, muss es seine eigene Arbeit sein. Im pmaports-Klon nie `git push` – `origin` zeigt auf das offizielle GitLab.
- Schreibende Gerätebefehle (`fastboot flash/erase/flashing`, `pmbootstrap flasher flash_*`, `flash-all.sh`) nur nach ausdrücklicher Bestätigung.
- Bootloader NIE sperren, solange nicht Stock-Android installiert ist.
- Jeden Geräteversuch in `logbuch.md` eintragen.
- Interaktive Befehle (sudo, Passwortabfragen, `pmbootstrap init/install`) führt der Nutzer mit `! <befehl>` selbst aus.
- Nach jedem Arbeitsschritt den Abschnitt „Status“ aktualisieren.

## Wegweiser
- Roadmap: `docs/roadmap.md`
- Lokale pmaports-Commits als Patches: `patches/pmaports/` – **nach jedem neuen `local:`-Commit in pmaports neu exportieren** (Befehl in `docs/laptop-setup.md`)
- Specs: `docs/superpowers/specs/` (Phase 1: `2026-10-12-pixel6-pmos-phase1-design.md`, Phase 2: `2026-10-12-pixel6-phase2-phosh-touch-design.md`)
- Plan: `docs/superpowers/plans/2026-10-12-pixel6-pmos-phase1.md`
- Logbuch: `logbuch.md`
- Skills (verifiziert 2026-10-12):
  - `.claude/skills/oriole-flash` – bauen, installieren, RAM-Boot, dauerhaft flashen, Debug-Shell, Diagnose „springt zurück in Fastboot“
  - `.claude/skills/oriole-ssh` – USB-Netz + SSH herstellen (ohne NetworkManager-Profil!), Prüfkette
  - `.claude/skills/oriole-recovery` – zurück zu Stock-Android (flash-all.sh), Bootloader-Sperre
  - `.claude/skills/oriole-ui` – Phosh/Touch prüfen, Skalierung, Tastatur, USB-Modus „Developer“, Deutsch
