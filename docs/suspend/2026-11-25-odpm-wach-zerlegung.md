# Wachstrom bei Display aus nach PMIC-Schienen (ODPM) – 2026-11-25

Kernel r272, Gerät r36. CPD und SICD im Betrieb sind an, das Display ist aus, WLAN verbunden und im Suspend-Modus. Gemessen wurde mit `tools/odpm/odpm.py`, je Satz 60 s. Werte sind die Ausgangsleistung der Schiene in mW. Kanäle unter 1 mW sind weggelassen. Die Messer haben Offsets von etwa 1–3 mW; BB_HLDO ist nicht belastbar (Zerlegung vom 24.11.).

## Größte Posten

| Schiene | wach | deep (24.11.) | Bemerkung |
|---|---|---|---|
| S9M_LLDO3 (Buck, speist LDOs) | **220** | 4 | Eingang u. a. für L3M/L4M (vermutet) |
| **L3M** („IO“, 0,725–1,3 V, Android `always-on`, `SEC_OPMODE_SUSPEND`) | **120–123** | 0,6 | unabhängig von USB (HSI0 aus: 120,5) |
| **L4M** („IO“, 1,6–1,95 V, wie L3M) | **65** | 0,3 | unabhängig von USB |
| S7S_MLDO (Buck, speist LDOs) | 135 (USB ab), 217 (USB an) | 16 | mit USB +80 mW für L8M/L9M/L7M |
| S6S_LLDO4 | 39–48 | 16 | |
| S8M_LLDO2 | 18–43 | 12 | |
| L2M_ALIVE (DDR, 1,8 V) | 37,5 | 9,0 | |
| S3S_LLDO1 | 17–29 | 7 | |
| L15M_VDD_SLC_M | 18 | – | |
| S1M_VDD_MIF / S5M_VDD_INT | 15–18 / 15–19 | 3,6 / – | |
| L8S_UFS_VCCQ | 7–13 | 3,6 | |
| L12M_VDD_CPUCL0_M | 8 | – | |

Nur mit USB: L8M_USB 57, L9M_USB 62, L7M_VDD_HSI 17, L10M_USB 7 mW. Bei Kabel ab sind sie aus (HSI0).

## Folgerung und nächste Schritte

- **L3M und L4M (zusammen ~185 mW Ausgang, ~220 mW an LLDO3) sind der größte Einzelposten im Wachzustand.** Das sind laut Android-DT die IO-Versorgungen des SoC. Androids Bezugswert für den wachen Leerlauf (`cpu.idle` 28,6 mA ≈ 110 mW am Akku) liegt unter diesem einen Posten. Entweder zieht Android hier deutlich weniger, oder `cpu.idle` meint etwas anderes. Zuerst klären, was an L3M/L4M hängt:
  - REA der Versorgungszuordnung, Schaltplan-Namen im Android-DT, `subsys-name = "IO"`.
  - Messen, ob L3M mit CPU-Last, UFS-Zugriffen, WLAN-Verkehr oder MIF-Stufe skaliert.
  - Androids Schienenwerte (`dumpsys powerstats` bzw. ODPM-iio unter Stock) zum Vergleich, falls je ein Android-Lauf möglich ist.
- Messhilfe: `scripts/odpm-ab.sh <Satz>` (USB nachgestellt ab, 60 s, Protokoll `/var/tmp/odpm-ab.log`).

## Nachtrag 19:00 – woran L3M/L4M hängen

- **WLAN an/aus:** keine Änderung (L3M 124,4 gegen 124,7 mW, L4M 65,3 gegen 65,2 mW). Weder WLAN-PCIe noch USB (siehe oben) hängen daran.
- **UFS-Lesen** (`dd` von `/dev/sda`, 20 s): L3M 124 → **192 mW**, L4M 65 → 76 mW, L8S_UFS_VCCQ 11 → 495 mW, S9M_LLDO3 221 → 305 mW. Die UFS-PHY hängt also (auch) an L3M.
- **UFS im Leerlauf:**
  - Der Port nutzt Clock-Gating mit Hibern8 (150 ms, `UFSHCD_CAP_HIBERN8_WITH_CLK_GATING`). Auto-Hibern8 meldet er als „Not supported“.
  - Die SCSI-LUs stehen auf `power/control=on`, eine UFS-Runtime-PM gibt es also nicht.
  - Android (`quellen/soc/gs/drivers/ufs/ufs-exynos.c`) nutzt Auto-Hibern8 (`ah8_ahit`, `hba->ahit`). Einstellungen zur Runtime-PM fehlen dort; der Suspend-Rückruf zieht wie im Port die Reset-Leitung und schaltet die PHY ab.
  - Der Ruhewert von L3M dürfte bei Android deshalb ähnlich liegen. Belegt ist das nicht.
- **Offen:**
  - Was den Ruhewert von L3M (124 mW) ausmacht, wenn UFS ruht.
  - Ob Auto-Hibern8 wie bei Android (statt 150 ms Software-Gating) messbar spart.
  - Androids Werte je Schiene zum Vergleich (Stock-ODPM).

