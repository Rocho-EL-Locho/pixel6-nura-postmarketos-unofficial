# Android-Bezugswert für den Schlafstrom (S.2.3)

Stand 2026-11-25. Reine Lese-Analyse, kein Gerätezugriff.

## Quelle

Googles Energiemodell fürs Pixel 6: `res/xml/power_profile.xml` im Overlay
`/vendor/overlay/framework-res__oriole__auto_generated_rro_vendor.apk` aus dem Stock-`vendor.img`
(CP3A.261005.002.A1, `stock/vendor-extrakt/vendor.img`). Binär-XML mit einem kleinen eigenen Leser dekodiert,
Klartext: `2026-11-25-android-power-profile-oriole.xml.txt`. BatteryStats rechnet damit den Verbrauch; die Werte
misst Google je Gerät am Akku (mA).

## Werte, die den Schlaf betreffen

| Eintrag | Wert | Bedeutung |
|---|---|---|
| `cpu.suspend` | **10 mA** | Gerät im Systemschlaf (Grundlast, ohne Funk-Anteile) |
| `cpu.idle` | 28,6 mA | wach, Kerne im Leerlauf |
| `modem.controller.sleep` | 2 mA | Modem eingebucht, schlafend (fehlt im Port: Modem nicht in Betrieb) |
| `wifi.controller.idle` | 38 mA | WLAN-Funk hört (nur der Zeitanteil, den die Firmware als „idle“ meldet; „sleep“ zwischen den DTIM-Fenstern zählt Android mit 0) |
| `bluetooth.controller.idle` | 2,2 mA | |
| `battery.capacity` | 4614 mAh | Nennwert (Gauge im Port: 4524 mAh) |

Dazu `res/xml/irq_device_map.xml`: Android ordnet die Weckquellen `rtc-alarm0` (Alarm), `dhdpcie_host_wake` (WLAN),
`cp2ap_wakeup` (Mobilfunk), `MAILBOX_AOC2APxE00` (Sprach-Trigger) und `MAILBOX_AOC2APx100` (Sensoren) zu.

## Einordnung

- Port (Kernel r263–r266, deep, WLAN verbunden, Kabel ab bzw. HSI0 aus): **15–17 mA**. Androids Modell für
  denselben Zustand: 10 mA Grundlast + WLAN-Anteil (bei DTIM-Schlaf wenige Prozent „idle“ × 38 mA ≈ 1–2 mA) –
  ohne Modem also etwa **11–12 mA**. Der Abstand beträgt damit etwa **3–6 mA** (≈ 11–22 mW am Akku).
- Vorsicht: `power_profile.xml` ist ein Rechenmodell mit Googles Messwerten, kein Messprotokoll desselben Aufbaus;
  unser Ladungszähler löst 1 mAh auf (eine Stunde ⇒ ±1 mA). Ein Vergleich mit gleichem Aufbau bräuchte Stock-Android
  (`flash-all.sh`, löscht das Rootfs – nicht geplant).
- Die Schienen-Zerlegung (Nachtrag 2026-11-25 in `2026-11-24-odpm-deep-zerlegung.md`) zeigt keine PMIC-Schiene, die
  bei uns an ist und bei Android aus. Kandidaten für den Rest: WLAN im Schlaf (Anteil ungemessen; „deep mit
  getrenntem WLAN“ nur mit dem Nutzer am Handy), Verbraucher an BB_HLDO außerhalb der PMIC-Messer, Ein- und
  Aufwachphasen im Mittel (der Einschlafdienst wartet 20–28 s wach statt Androids Wakelock-Takt).
- Der Haptik-Treiber (Googles cs40l2x, `cirrus,hiber-enable` wie Stock) legt den Chip nach 3 s über Runtime-PM in
  Hibernation – wie Android; am Gerät noch über `runtime_status` zu bestätigen.
