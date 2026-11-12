# Speichertakt-Regler `gs101-mif`: Reset beim Kamerastart – Stand 2026-11-12 09:20 (Baurechner)

Vorgeschichte: `docs/mif/2026-11-11-mif-regler-stand.md`. Messungen und Tabelle: Logbuch 2026-11-12, Beleg `docs/mif/2026-11-12-kamerafolge-resets.log`.

## Ergebnis
- r189 (Regler ohne INT) besteht Durchsatz, Leerlauf, s2idle (6/6) und glmark2 (973), **setzt das Handy aber beim 2./3. Kamerastart in Folge hart zurück**. Nicht flashen.
- **Belegt:** Hoher Speichertakt bei INT = 200 MHz ist der Auslöser (INT von Hand auf 465 MHz: 18/18 gut; zurück auf 200 MHz: sofort wieder Reset). Android führt INT mit (`mif_int_map`).
- r190 führt INT wie Android mit. Damit 26 bzw. 29 gute Starts, dann doch ein Reset bzw. Stillstand. **Auch r190 nicht flashen.**

## Nachtrag 09:50 – Grundlinie
r190 mit `cpu=0`: Reset beim 22. Start. **Reines r180 (geflasht, Paket r180): Reset beim 24. Start.** Der seltene Reset ist also ein Kamerafehler von r180 und kein Fehler des Reglers. Für den Regler heißt das: r190 (mit INT-Kopplung) ist bei der Kamera nicht schlechter als r180; Punkt 2 unten entfällt für den Regler. Der Kamerafehler wird getrennt verfolgt (Aus/Ein zwischen zwei Kameraläufen, siehe Logbuch).

## Offen (in dieser Reihenfolge) – Stand vor der Grundlinie
1. **Grundlinie:** r190 im RAM, `echo 0 > /sys/module/gs101_mif/parameters/cpu`, `sh /var/tmp/camfolge.sh 30` (90 Starts), am besten zweimal. Dasselbe auf dem reinen r180 (geflashter Stand, Paket r180). Kommt der Reset auch dort, ist es ein Kamerafehler unabhängig vom Regler (dann auch der r188-Befund „`cam -c 3` nach deep-Versuch“ neu bewerten) und der Regler ist mit der INT-Kopplung fertig.
2. Tritt er nur mit Regler auf: per REA klären, wie Android Kamera und Speicher-/Bustakt zusammenhält, nicht weiter probieren:
   - LWIS setzt beim Einschalten jedes Kamerablocks eine Untergrenze für dessen Taktfamilie (CAM/INTCAM/TNR, `core_clock_qos = 67000`) und INT ≥ 200 MHz (`quellen/gm-lwis/platform/anchorage/lwis_platform_anchorage.c`); die HAL setzt je Szenario weitere Werte (auch MIF/INT). Unsere Treiber fordern nichts an; die ACPM-Takte CAM/INTCAM/TNR (Index 8–10) stehen auf Bootloader-Stufe.
   - Androids DVFS-Manager (`dm-index`, Abhängigkeiten zwischen den Domänen aus der ECT) – welche Mindeststufen MIF/INT gelten bei aktiver Kamera?
   - Naheliegender Nachbau: `gs101-csis` meldet über `gs101_mif_anfordern()` eine eigene Quelle „Kamera“ an, solange die Kamera eingeschaltet ist (fester Speicher- und Bustakt wie Androids Szenario, kein Umschalten während Ein/Aus der Kameradomänen).
3. Danach Abnahme wie gehabt: Kamerafolge ≥ 90 Starts, Schlafschleife, glmark2, Ton, Leerlaufstrom; erst dann Freigabe zum Flashen.

## Handy
Geflasht r180. Auf dem Rootfs liegt nach den RAM-Tests das Kernelpaket **r190**; für den Alltag das r180-Paket zurückspielen:
`scp -l 48000 ~/.local/var/pmbootstrap/packages/edge/aarch64/linux-postmarketos-gs101-7.3-r180.apk user@172.16.42.1:/var/tmp/` und auf dem Handy `sudo apk add --no-network --allow-untrusted /var/tmp/linux-postmarketos-gs101-7.3-r180.apk` (danach `/boot/boot.img` gegen `stock/e2-r180/` prüfen: `089a3eb6…`).

## Werkzeuge
`scripts/camfolge.sh N` (Kameras 1–3 ohne Pause, N Runden, schreibt vor jedem Start den Reglerstand), `tools/mifrate` (INT/MIF von Hand), Schalter `hoch`/`mittel`/`niedrig` = 101 schalten einzelne Stufen ab.
