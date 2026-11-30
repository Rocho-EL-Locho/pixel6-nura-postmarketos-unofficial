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
  Hibernation – wie Android; am Gerät bestätigt 2026-11-30 (r281: `4-0043 cs40l25a` `runtime_status` suspended, 3,3 s aktiv gegen 234 s ruhend).

## Geprüfte Kandidaten für den Rest (Quellen, 2026-11-25 13:00–13:30)

- **Bluetooth-Schlafmodus:** Androids HAL (`/vendor/bin/hw/android.hardware.bluetooth-service.bcmbtlinux`, Funktion bei
  Datei-Offset 0x1109d4: `mov w1, #0xfc27; mov w2, #0xc`) schickt dem Chip „Set Sleep Mode“ mit einem von zwei
  12-Byte-Sätzen: `01 01 01 01 01 01 01 00 00 00 00 00` (Offset 0x2a564) bzw. `01 18 18 01 …` (0x2a570, Leerlaufschwellen
  24 statt 1, abhängig von einer globalen Betriebsart). Felder wie in `hci_bcm` (`struct bcm_set_sleep_mode`):
  UART-Schlafmodus, Leerlaufschwelle Host/Chip, BT_WAKE und HOST_WAKE aktiv high, Host-Schlaf bei SCO erlaubt,
  Schlaf und LPM kombiniert, kein Tristate, **HOST_WAKE als Pegel** (letztes Byte 0). Mainline-`hci_bcm` schickt
  `01 02 02 01 01 01 01 00 00 00 00 01` (Schwellen 2 × 300 ms, HOST_WAKE gepulst; HOST_WAKE-Polarität aus dem Pin
  gpa6-6 = high wie Android). Für den Schlafstrom gleichwertig; ob der Chip wirklich schläft (Runtime-PM des
  serdev-Geräts nach 5 s, BT_WAKE gpp14-3 low), ist am Gerät zu prüfen.
- **NFC-Taktausgang:** Googles `st21nfc` (google-modules/nfc, Zweig android-gs-raviole-mainline) setzt Bit 0 im
  PMU-Register `pmu_clk_pad` = 0x3e80 (`PAD_CTRL_CLKOUT0`) nur, solange das Gerät offen ist (NFC-Dienst an), und
  löscht es beim Schließen; im Systemschlaf fasst er das Register nicht an, `reset-gpios` bleibt nach dem Probe high.
  Der Port hat keinen NFC-Treiber und schreibt das Register nie – der Wert stammt vom Bootloader. Lesen mit
  `scripts/pmu-reg-lesen.sh 3e80` (nur dieses Register über die SMC-Regmap).
- **BB_HLDO:** im Android-DT (`gs101-pmic.dtsi`) ohne eigene Verbraucher, versorgt die Hochvolt-LDOs des S2MPG11
  (`subsys-name = "LDO"`) – kein weiterer Kandidat.


## Nachtrag 2026-11-30: Alltag und Wachphasen

- Wochenende im Alltag (r278 + Gerät r38, ohne Kabel, 47,5 h, davon 47,4 h deep, Nutzung eingeschlossen): **≈ 14 mA**.
- Die Wachphasen sind kein nennenswerter Posten mehr: Gerät r38 (Wakelock-Ersatz) und Phosh r100 (keine 5-s-Wartezeit
  von logind) – bei einem Wecken pro Minute 29 mA, im Alltag (29 Schlafphasen in 47 h) unter 0,1 mA im Mittel.
- Verbleibender Abstand zu Androids ~11–12 mA also im Tiefschlaf selbst: WLAN im Schlaf (Anteil ungemessen, „deep mit
  getrenntem WLAN“ nur mit dem Nutzer) und die LLDO-Lasten (S6S/S7S/S8M/S3S).
