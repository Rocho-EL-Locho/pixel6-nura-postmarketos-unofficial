# Spike: Suspend auf gs101 (2026-10-16)

**Frage:** Kommt das Pixel 6 mit Kernel r58 aus `s2idle`/`deep` zurück, und wo hängt es?
**Antwort: Nein – beide hängen. Ursache liegt in einem späten bzw. noirq-Rückruf eines Treibers (welcher, ist offen).** Suspend bleibt im Gerätepaket gesperrt.

## Befunde

| Versuch | Ergebnis |
|---|---|
| `rtcwake -m freeze -s 30` (r58) | hängt, kein Aufwachen, harter Neustart |
| `pm_test=freezer`, `devices` mit `freeze` und `mem` (r59, RAM-Boot) | **alle durch** (je ~6 s) – alle Treiber überstehen ihren normalen Suspend/Resume |
| `pm_test=platform` mit `mem` (r59) | hängt |
| `pm_test=platform` (r60, Lockup-Erkennung, `panic=5`) | Selbstneustart nach ~35 s |
| `pm_test=platform` mit allen CPU-C2-Zuständen aus (r60) | hängt **ohne** Selbstneustart (vermutlich alle Kerne fest, z. B. Bus-Hänger) |
| ramoops/pstore (`0xfd3ff000`, 4 MB wie Android) | eingerichtet, aber **nach jedem Neustart leer**, auch nach absichtlicher Panik (`sysrq c`) → Bootloader löscht den Bereich oder Neustart ist kalt |

`pm_test=platform` führt nur die späten und noirq-Rückrufe aus (Suspend und Resume) – PSCI hat keine eigenen Plattform-Rückrufe. Daher steckt der Hänger in einem `suspend_late`/`suspend_noirq`/`resume_noirq`/`resume_early` eines gebundenen Treibers. Kandidaten (gebundene Treiber mit solchen Rückrufen): `exynos-pmu` (setzt nur `sys_insuspend`, CPU-C2-Test spricht dagegen), `exynos-usi`, `samsung-pinctrl`, `exynos5-hsi2c`, genpd (`pmdomain`, eigene DPU/DISP-Domänen), `pcieport`/`pcie-gs101` (WLAN), `samsung-uart` (BT), `simple-pm-bus`.

## Nebenbefund: GPS-Treiber

`drivers/misc/bcm47765/bbd.c:807` meldet einen PM-Notifier an (`register_pm_notifier`), aber nie wieder ab. Nach `rmmod bcm47765` springt jeder Suspend in entladenen Code (Oops in `notifier_call_chain`, beobachtet 13:53). Muss in Patch 0013 behoben werden (`unregister_pm_notifier` in `bbd_exit`).

## Lehren für den nächsten Anlauf

- Diagnose-Kernel **nur im RAM** booten (r59-Art, ohne `panic`-Automatik): Ein geflashter Kernel mit Lockup-Panik führte nach dem Oops in eine Bootschleife.
- Eingrenzen durch **Weglassen**: vor `pm_test=platform` Treibergruppen entladen/abbinden (zuerst WLAN/PCIe, BT/USI16, GPS/USI5 – erst nach dem bbd-Fix; dann I²C, Anzeige). Jeder Hänger braucht Power+Leiser → Fastboot → RAM-Boot.
- `pm_print_times`/`pm_async=0` helfen nur, wenn das Log ankommt; ohne pstore bräuchte es eine andere Ausgabe (z. B. Ergebnis per Weglassen, oder Debug-Ausgabe auf ein Gerät, das bis noirq aktiv bleibt).
- Ein abgebrochener Tool-Aufruf kann trotzdem schon gelaufen sein (hier: Sperrdatei + Neustart) – Zustand danach immer prüfen.

## Stand nach dem Spike

r58 wieder geflasht (Abbilder bitgleich mit 2026-10-14: `36012748…`, `01bf67e4…`), Paket r58 installiert, Sperrdatei entfernt. Wegwerf-Stände: pmaports-Zweig `spike/suspend` (r59/r60-Konfiguration, Patch `0014-spike-ramoops.patch`), Kernel-Zweig `suspend-spike` (ramoops-Knoten). Nicht in `local/x1-akku` übernommen.
