# Ledger — Phase 5d (Energiedomänen)
Spec: docs/superpowers/specs/2026-10-13-pixel6-phase5d-energiedomaenen-design.md
Plan 5d.1: docs/superpowers/plans/2026-10-13-pixel6-phase5d1-ungenutzte-domaenen.md
Setup: Ruling: Nutzer 2026-10-13 „zweistufig“ – 5d.1 ungenutzte Domänen (Linaro v8), 5d.2 DPU/DISP bei Display aus — Kosten falls falsch: keine, 5d.1 ist Grundlage für 5d.2
Setup: Ruling: Koordinator führt 5d.1 selbst aus (fremder, geprüfter Code + DT), Abschluss-Review durch frischen Subagenten — Kosten falls falsch: weniger Zwischenreviews
Task 0: complete (Bäume gleich, GL c2165da2…; pmaports local/x1-akku pkgrel 25; Ausgangsmessung r25 Display aus 235 mA Mittel/Median, 40 Werte)
Task 0: Ruling: Messung mit neuem Logger `~/stromlog5d.sh` (10 min, mit `dpms`) statt `stromkurz.sh` – Phosh schaltet beim Kabelziehen das Display ein, nur Werte mit Kabel 0 und `Off` zählen — Kosten falls falsch: keine
Task 1: complete (Linaro v8 Patches 5–10 per git am auf beiden Bäumen, W=1 sauber)
Task 2: complete (DT 13 Domänen + 13 DTZPC, dtb W=1 0 Warnungen, 13 gs101-pd-Knoten; Kernel 88ba54b28 / 3c9e7d454, GL 903e809f…)
Task 3: complete (r26: 13 Domänen off laut genpd und PMU, kein -ENOENT, keine neuen Fehler, 5× Aus/An ok, glmark2 1163, Display aus 201 mA statt 235 mA)
Task 4: Neustart/Ausschalten (a) reboot bootloader, (b) poweroff + Power/Leiser, (c) reboot → r25 – alle ok; Bootloader schaltet die Domänen beim Warmstart wieder an
Task 4: Ruling: Nutzung verkürzt akzeptiert (Nutzer 2026-10-13: […]; laut Uhren ~2,5 min statt 30 min, Journal sauber, 13 Domänen weiter aus, CMA frei 98 MB) — Kosten falls falsch: seltene Spätfehler erst im Alltag sichtbar
