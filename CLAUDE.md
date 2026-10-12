# Pixel 6 (google-oriole) – postmarketOS, privates Projekt

## Status
- Phase: 1 – Booten + SSH über USB
- Git-Branch: `phase1`
- Erledigt: Task 1–3 (Host-Werkzeuge, pmbootstrap init, Images mit pmos.debug-shell gebaut)
- Nächster Schritt: Task 4 (Gerät vorbereiten: Update, Factory-Image, Bootloader entsperren) im Plan `docs/superpowers/plans/2026-10-12-pixel6-pmos-phase1.md`
- Fortschritts-Ledger: `.superpowers/sdd/2026-10-12-pixel6-pmos-phase1/progress.md`

## Fakten
- Gerät: Google Pixel 6, Codename `google-oriole`, SoC Google Tensor gs101
- Gerätepaket: `pmaports/device/testing/device-google-oriole` (deviceinfo: fastboot, header_version 4 → boot.img + vendor_boot.img, vbmeta wird mit disable-verification geflasht)
- `pmbootstrap flasher boot` nutzt bei header_version ≥ 3 `fastboot stage vendor_boot.img` + `fastboot boot boot.img` – `--cmdline` wirkt dabei NICHT; Kernel-Parameter über `kernel-cmdline.conf` im Gerätepaket setzen.
- Kernel: `linux-postmarketos-gs101` (7.0.6 aus edge; Quelle inzwischen https://gitlab.postmarketos.org/soc/tensor-exynos/linux)
- Ausweichweg B: pmaports MR !9733 (Kernel 7.3) → lokaler Branch `local/mr9733`
- Anzeige nur simplefb, kein DRM, kein Touch
- pmbootstrap 3.12.0, Kanal `systemd-edge` (console-UI → systemd), UI console, Arbeitsverzeichnis `~/.local/var/pmbootstrap`, Config `~/.config/pmbootstrap_v3.cfg`
- Gerätebenutzer `user`, Hostname `pixel6`, SSH-Pubkeys aus `~/.ssh/*.pub` werden installiert
- pmaports-Klon: Branch `local/oriole` auf Basis `ec98dddc8d` (origin/main)
- USB-Netz: Gerät 172.16.42.1, Host 172.16.42.2
- Firmware/Build-Nummer des Handys: (wird in Task 4 eingetragen)
- Locale im Image: `en_US.UTF-8` (pmbootstrap 3.12.0 bricht bei `de_DE` mit console-UI ab – fehlende `/etc/profile.d/10locale-pmos.sh`)
- Debug-Shell aktiv durch pmaports-Commit `3ecafa9992` (Task 6 macht ihn rückgängig)

## Regeln
- NICHTS upstream einreichen (postmarketOS verbietet KI-generierte Beiträge). Will der Nutzer beitragen, muss es seine eigene Arbeit sein.
- Schreibende Gerätebefehle (`fastboot flash/erase/flashing`, `pmbootstrap flasher flash_*`, `flash-all.sh`) nur nach ausdrücklicher Bestätigung.
- Bootloader NIE sperren, solange nicht Stock-Android installiert ist.
- Jeden Geräteversuch in `logbuch.md` eintragen.
- Interaktive Befehle (sudo, Passwortabfragen, `pmbootstrap init/install`) führt der Nutzer mit `! <befehl>` selbst aus.
- Nach jedem Arbeitsschritt den Abschnitt „Status“ aktualisieren.

## Wegweiser
- Spec: `docs/superpowers/specs/2026-10-12-pixel6-pmos-phase1-design.md`
- Plan: `docs/superpowers/plans/2026-10-12-pixel6-pmos-phase1.md`
- Logbuch: `logbuch.md`
- Skills (sobald verifiziert): `.claude/skills/oriole-flash`, `oriole-ssh`, `oriole-recovery`
