# Schlafstrom im deep nach PMIC-Schienen zerlegt (2026-11-24, Kernel r247 aus dem RAM)

Aufbau: `scripts/odpm-schlaf.sh "0 1 2 3 4 5" "60 360"` – deep (`sleep_mif +1` in allen Fenstern), USB-Domäne HSI0 aus
(Gadget gelöst, Rolle `none`), Kabel steckt, Lader aus, WLAN verbunden, AoC läuft, Gerät r30. Je Messer-Satz zwei Fenster
(60 s und 360 s Schlaf); die Differenz der Energien geteilt durch die Differenz der Fensterlängen ist die reine
Schlafleistung (Wachzeit vor/nach dem Schlaf fällt heraus). Rohdaten: `2026-11-24-odpm-deep-r247.txt`,
Auswertung `scripts/odpm-schlaf-auswertung.py`. Messer = PMIC-Leistungsmesser nach Androids ODPM (`tools/odpm/odpm.py`),
ohne Androids Offset-Abgleich.

## Ergebnis
- **Bucks zusammen 273 mW gemessen** (S2MPG10 42 mW, S2MPG11 231 mW). Die LDOs hängen an den Bucks und zählen nicht zusätzlich.
- **BB_HLDO (Buck-Boost, ~3,4 V) allein 174 mW** (drei Sätze: 179 / 167 / 176). Die PMIC-LDOs an dieser Schiene
  (L10M, L21M, L22M, L26M, L27M, L4S, L6S, L13S …, dazu Buck D = 0) erklären davon unter 10 mW.
- Übrige Bucks zusammen ~99 mW: S7S_MLDO 16, S6S_LLDO4 16, S8M_LLDO2 12, S3M_VDD_CPUCL1 8, S3S_LLDO1 7, S4S_VDD2H_MEM 6,5,
  S10S_VDD2L 6, S6M 4, S9M 4, S4M_CPUCL0 4, S1M_VDD_MIF 3,7, S7M 3,2, S2S_VDD_G3D 2,2 (G3D-Domäne ist aus!), S10M_VDD_TPU 1,8,
  S9S_VDD_AOC 1,5, S2M_CPUCL2 1,3. S5M_VDD_INT, S1S_VDD_CAM, S8S, SD = 0.
- Auffällige LDOs: L2M_ALIVE 9,0, L2S_VDD_AOC_RET 3,7, L8S_UFS_VCCQ 3,6, L12S „unused“ 3,3, L1M_ALIVE 2,8, L6S_PROX 2,8,
  L5S „unused“ 2,3, L31M_NFC 2,0, L25M_TSP_DVDD 1,9, L26M_TS_AVDD 1,7 (Touch bleibt versorgt), L3S „unused“ 1,6, L14S/L4S_UWB je ~1,5.

## Einordnung (Vorsicht)
- **Die Messer lesen in der Summe zu hoch:** Der Ladungszähler ergibt über die sechs langen Fenster 32 mAh in 2202 s = 52 mA
  ≈ 230 mW am Akku einschließlich ~10 s Wachzeit je Fenster, also etwa 200 mW im Schlaf – weniger als die 273 mW der Bucks,
  obwohl Wandlerverluste noch dazukämen. Am wahrscheinlichsten liest der BB-Messer zu hoch (eigene Auflösung, kein
  Offset-Abgleich); abgeschaltete Bucks zeigen sauber 0, die Buck-Messer haben also keinen nennenswerten Offset.
  Rechnet man rückwärts (200 mW − ~110 mW für die übrigen Bucks samt Verlusten), bleiben für BB_HLDO **grob 90 mW**.
- So oder so ist **BB_HLDO der größte Einzelposten** im Tiefschlaf (ein Drittel bis zwei Drittel), und seine Last liegt
  außerhalb der gemessenen PMIC-LDOs – also an Bausteinen, die direkt an der 3,4-V-Schiene hängen.

## Gegenprobe des BB-Messers (2026-11-24 10:05, r248, wach) – Absolutwert nicht belastbar
- **UFS-Last** (`dd … oflag=direct`, je 8 s, 2 Runden): Buck D (UFS-VCC, Eingang = BB_HLDO, eigener Messer) 0 → 286 / 288 mW,
  BB_HLDO 194 → 418 bzw. 188 → 421 mW, also **+228 mW am BB-Messer für +287 mW Ausgangsleistung eines Verbrauchers
  an derselben Schiene** (erwartet wären > 287 mW). Die Auflösungen in `odpm.py` stimmen mit Androids Treiber überein
  (`BB_POWER` 0,010989 mW/LSB, `VM_POWER` für Buck D/A/7S).
- **Display an/aus:** L22M_DISP_VCI +12,8 mW, BB_HLDO nur +6 mW (ein Fenster je 10 s, grob).
- Der BB-Messer folgt Laständerungen also nur zu etwa 0,5–0,8; zusammen mit der Akku-Bilanz (Summe der Messer zu hoch)
  heißt das: er hat einen großen positiven Offset. **Die 174 mW sind kein gültiger Absolutwert**, und „BB_HLDO ist der
  größte Posten“ ist damit **nicht belegt**. Androids Offset-Abgleich (`DSM_TRIM`) betrifft nur den S2MPG10, nicht diesen Kanal.
- Belastbar bleibt: Akku-Bilanz im deep ≈ 190–200 mW; gemessene Bucks ohne BB ≈ 99 mW (mit Wandlerverlusten ~110 mW);
  **Rest ≈ 80–90 mW** für BB_HLDO **und** alles, was nicht an PMIC-Bucks hängt (Verbraucher direkt an der Systemschiene,
  Ruhestrom der PMICs, Lader/Gauge). Wie sich dieser Rest aufteilt, ist offen.

## Nächste Schritte
1. Den Rest von 80–90 mW anders eingrenzen (der BB-Messer taugt dafür nicht): Differenzmessungen am Ladungszähler über
   lange Fenster (z. B. WLAN-Chip aus, AoC aus, einzelne Schienen aus), Androids Offset-Abgleich (`DSM_TRIM`, nur S2MPG10) nachtragen.
2. Herausfinden, was außer den PMIC-LDOs an BB_HLDO hängt (Android-DT: Verbraucher von `s_buckboost_reg`, Schaltplan-Namen;
   Kandidaten: WLAN/BT-Chip, UWB, Haptik, Display-Treiber, Fingerabdruck, Kamera-PMIC, NFC) und was Android davon im Schlaf abschaltet.
3. Kleine, sichere Posten: Touch (L25M/L26M) im Schlaf, „unused“-LDOs L3S/L5S/L12S (zusammen ~7 mW), UWB (L4S/L14S), NFC (L31M),
   S2S_VDD_G3D 2 mW bei abgeschalteter G3D-Domäne – jeweils erst in Androids Regler-DT und Treibern nachsehen.

## Ausgabe der Auswertung
```
Satz 0 Dauer 60: gültig – 07:55:57 Fenster 72 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 1 mAh, WLAN ok
Satz 0 Dauer 360: gültig – 08:02:04 Fenster 367 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 6 mAh, WLAN ok
Satz 1 Dauer 60: gültig – 08:03:11 Fenster 67 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 1 mAh, WLAN ok
Satz 1 Dauer 360: gültig – 08:09:18 Fenster 367 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 5 mAh, WLAN ok
Satz 2 Dauer 60: gültig – 08:10:25 Fenster 67 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 2 mAh, WLAN ok
Satz 2 Dauer 360: gültig – 08:16:32 Fenster 367 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 5 mAh, WLAN ok
Satz 3 Dauer 60: gültig – 08:17:39 Fenster 67 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 1 mAh, WLAN ok
Satz 3 Dauer 360: gültig – 08:23:46 Fenster 367 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 5 mAh, WLAN ok
Satz 4 Dauer 60: gültig – 08:24:53 Fenster 67 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 2 mAh, WLAN ok
Satz 4 Dauer 360: gültig – 08:31:00 Fenster 367 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 5 mAh, WLAN ok
Satz 5 Dauer 60: gültig – 08:32:07 Fenster 67 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 1 mAh, WLAN ok
Satz 5 Dauer 360: gültig – 08:38:14 Fenster 367 s, geschlafen als (deep), MIF-Aus +1, hsi0 off-0, Akku 6 mAh, WLAN ok

Schlafleistung je Schiene (mW), Mittel über die Sätze:
  m:B1   S1M_VDD_MIF                3.71  (3.74, 3.67)
  m:B2   S2M_VDD_CPUCL2             1.28
  m:B3   S3M_VDD_CPUCL1             8.26
  m:B4   S4M_VDD_CPUCL0             3.95
  m:B5   S5M_VDD_INT               -0.01  (-0.02, 0.00)
  m:B6   S6M_VDD_CPUCL2_M           4.10
  m:B7   S7M_VDD_INT_M              3.22  (3.22, 3.22)
  m:B8   S8M_LLDO2                 11.72  (14.45, 9.00)
  m:B9   S9M_LLDO3                  4.12  (3.14, 5.10)
  m:B10  S10M_VDD_TPU               1.84
  m:L1   L1M_ALIVE                  2.83  (2.85, 2.82)
  m:L2   L2M_ALIVE                  8.99  (8.99, 8.99)
  m:L3   L3M                        0.64
  m:L4   L4M                        0.31
  m:L5   L5M_TCXO                   0.05
  m:L6   L6M_PLL                    0.08
  m:L7   L7M_VDD_HSI                0.83
  m:L8   L8M_USB                    0.11
  m:L9   L9M_USB                    0.12
  m:L10  L10M_USB                   0.18
  m:L11  L11M_VDD_CPUCL1_M          0.05
  m:L12  L12M_VDD_CPUCL0_M          0.19
  m:L13  L13M_VDD_TPU_M             0.11
  m:L14  L14M_AVDD_TCXO             0.11
  m:L15  L15M_VDD_SLC_M             1.45
  m:L16  L16M_PCIE0                 0.29
  m:L17  L17M_PCIE1                 0.26
  m:L18  L18M_PCIE0                 0.12
  m:L19  L19M_PCIE1                 0.11
  m:L20  L20M_DMICS                 0.27
  m:L21  L21M_DTLS                  0.82
  m:L22  L22M_DISP_VCI              0.18
  m:L23  L23M_DISP_VDDI             1.32
  m:L24  L24M_UNUSED                0.08
  m:L25  L25M_TSP_DVDD              1.94
  m:L26  L26M_TS_AVDD               1.74
  m:L27  L27M_UDFPS_AVDD            0.18
  m:L28  L28M_DISP_VDDD             0.13
  m:L29  L29M_UNUSED                0.10
  m:L30  L30M_UNUSED                0.09
  m:L31  L31M_NFC                   1.97
  s:B1   S1S_VDD_CAM               -0.00
  s:B2   S2S_VDD_G3D                2.15
  s:B3   S3S_LLDO1                  7.19  (7.20, 7.18)
  s:B4   S4S_VDD2H_MEM              6.47  (6.14, 7.08, 6.17)
  s:B5   S5S_VDDQ_MEM               0.45  (0.41, 0.47, 0.46)
  s:B6   S6S_LLDO4                 15.94  (14.61, 17.27)
  s:B7   S7S_MLDO                  16.11  (13.65, 18.58)
  s:B8   S8S_VDD_G3D_L2             0.00
  s:B9   S9S_VDD_AOC                1.53  (1.41, 1.59, 1.60)
  s:B10  S10S_VDD2L                 5.91  (5.15, 6.29, 6.28)
  s:BA   SA (IO)                    1.22  (0.84, 0.54, 2.27)
  s:BB   BB_HLDO                  173.98  (178.52, 167.29, 176.13)
  s:BD   SD (UFS)                   0.00
  s:L1   L1S_VDD_G3D_M              1.70
  s:L2   L2S_VDD_AOC_RET            3.71  (3.77, 3.68, 3.68)
  s:L3   L3S_UNUSED                 1.64
  s:L4   L4S_UWB                    1.42
  s:L5   L5S_UNUSED                 2.32
  s:L6   L6S_PROX                   2.83
  s:L7   L7S_SENSORS                1.17
  s:L8   L8S_UFS_VCCQ               3.59  (3.74, 3.43)
  s:L9   L9S_GNSS_CORE              0.53
  s:L10  L10S_GNSS_RF               1.53
  s:L11  L11S_GNSS_AUX              0.77
  s:L12  L12S_UNUSED                3.30
  s:L13  L13S_DPAUX                 1.30
  s:L14  L14S_UWB                   1.54
  s:L15  L15S_UNUSED                0.77  (0.77, 0.76, 0.77)
PMIC m: Bucks 42.2 mW, LDOs 25.6 mW
PMIC s: Bucks 230.9 mW, LDOs 28.1 mW
```
