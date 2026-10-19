# E.2 – AoC-Treiber portieren (Weg zum Lautsprecher-Ton)

Stand 2026-10-19. Ziel: Googles GPL-`aoc`-Treiber (`quellen/gm-aoc`, `quellen/gm-aoc-ipc`,
`android17-6.18-gs101`) auf Kernel 7.3 portieren, damit der AoC wirklich hochkommt.
Danach erst ALSA/Audio. Der Spike (`tools/aoc-spike/`) hat gezeigt: GSA nimmt die signierte
`aoc.bin` an und meldet „läuft", aber der AoC schreibt nie seinen Kontrollblock – er hängt
vermutlich im Bootloader bei der APM-Mailbox (0x17630000, verschlüsselte ACPM-Firmware).

## ENTSCHEIDENDER FUND (2026-10-19, GPL `gsa_core.c`)
Der AoC-Start geht **nicht** über die GSA-Mailbox:
- `gsa_load_aoc_fw_image` (prüfen+laden) → GSA-**Mailbox** 0x17C90000 Kdo 90. (Spike ok.)
- `gsa_send_aoc_cmd(GSA_AOC_START)` → `gsa_tz_send_hwmgr_state_cmd` → **Trusty-IPC** an
  `com.android.trusty.gsa.hwmgr.aoc` (HWMGR_CMD_STATE_CMD, cmd=START). Dieser hwmgr-Start
  im Secure World programmiert die **AoC-SysMMU** (IOMMU-Tabelle der signierten Firmware)
  und holt den AoC sauber aus dem Reset.
- Unser Spike nahm Mailbox-Kdo 91 (→ „Zustand 4") – lädt, aber **ohne SysMMU-Programmierung**.
  Darum bootet der AoC ohne Adressübersetzung, erster Zugriff läuft ins Leere, kein
  Kontrollblock. Ursache geklärt. **Ohne Trusty-IPC kein AoC-Start.**

## Strategie
- **GSA-Mailbox-Shim** für LOAD (Kdo 90) wie im Spike (bewährt).
- **AoC-START braucht Trusty-IPC** an den schon signiert vorhandenen hwmgr-Dienst. Dazu die
  GPL-Trusty-Transportschicht (trusty-core/ipc/irq, google-modules/trusty) portieren –
  reiner Transport, **keine** Analyse/Änderung des Secure-Codes, wir senden nur die eine
  definierte START-Nachricht wie Android. (Vorherige Sitzung: an genau diesem Transport-Port
  stoppte zweimal ein automatischer Sicherheitsfilter – Risiko beim Nutzer.)
- **Android-Infrastruktur shimmen:** cpupm (`disable_power_mode`), itmon, gs-chipid,
  dbg-snapshot, exynos-pmu-if (nur Watchdog) → Stubs bzw. bekannte Werte
  (Chip rev 0x11, typ 0x01, product 0x09845000; Board-ID 0x20302, rev 0x10000).
- **ACPM-IPC** (Reset-Callback) für den ersten Boot stubben; mainline hat `exynos-acpm.c`,
  falls später gebraucht.
- Diagnose des echten Treibers nutzen (`aoc_monitor_online` „aoc init no respond",
  Watchdog, Ramdump), statt blind zu raten.

## Risiko
Hängt der AoC wirklich in der APM-Mailbox (verschlüsselte ACPM-Firmware), hilft auch der
echte Treiber nicht. Deshalb **früh validieren:** sobald der Treiber probt und `aoc_req`
quittiert + GSA-START abgesetzt ist, zeigt `aoc_did_become_online` vs.
`aoc_monitor_online`, ob der AoC antwortet. Erst danach in den vollen Port investieren.

## Schritte
### Phase A – Trusty-Transport (damit der AoC-Start über hwmgr geht)
1. [x] **Trusty-Transport** (core/irq/virtio/ipc/mem/log, google-modules/trusty) importiert
   (cherry-pick), auf 7.3 angepasst (map_phys/unmap_phys, strscpy, ARCH_HAS_DMA_OPS),
   in drivers/Kconfig+Makefile eingehängt – **kompiliert**. Zweig `linux/ e2-aoc-treiber`,
   Commits 084338a1a (Import) + 876518e80 (7.3).
2. [x] **DT**: trusty-Knoten in gs101.dtsi (android,trusty-smc-v1 + irq/log/virtio) – DTB baut.
3. [x] **pmaports** Zweig `local/e2-aoc`: Patches 0008 (DT) + 0020 (trusty) exportiert,
   Config TRUSTY*=m, APKBUILD-Quelle + pkgrel 84, Checksummen. **Kernelbau läuft.**
4. [ ] **RAM-Boot + Validierung Trusty:** probt trusty-core? kommt tipc-virtio mit der TEE
   hoch (`/dev/trusty-ipc-dev0` bzw. Kernel-API nutzbar)? trusty-log lesbar?
### Phase B – AoC-Start (kleinster Test zuerst)
5. [ ] **Kleines Startmodul** (statt gleich voller gm-aoc-Port): GSA-Mailbox-LOAD wie im Spike
   + tipc-Kanal zu `com.android.trusty.gsa.hwmgr.aoc` (Logik aus GPL `gsa_tz.c`), Nachricht
   HWMGR_CMD_STATE_CMD/START senden. Danach Kontrollblock (Magic 0xA0C00A0C) prüfen.
6. [ ] **Validierung:** kommt der AoC online (Magic da)? Wenn ja → voller gm-aoc-Port + ALSA.
   Wenn nein → genaue Fehlerstelle, dann entscheiden.
### Phase C – voller Treiber (erst nach erfolgreicher Validierung)
7. [ ] gm-aoc + gm-aoc-ipc + mailbox-wc + aoc_firmware portieren (Shims: gsa→Direkt/tipc,
   cpupm/itmon/gs-chipid/dbg-snapshot/exynos-pmu-if als Stub/Konstanten).
8. [ ] DT: `aoc_reserve@94000000`, `aoc@19000000`, `mbox_aoc@176a0000`. Dann ALSA/Audio.

## Nicht anfassen (hängt das Gerät auf / geflaggt)
- AP-Lesen von 0x17630000 (APM↔AOC), 0x176A0000 roh, AoC-PCU 0x19B00000.
- Secure-World-/Trusty-/ldfw-/ACPM-Dekompilierung.

Kernel-Zweig (Baurechner `linux/`): `e2-aoc-treiber` (Basis r82-Produktionsstand).
