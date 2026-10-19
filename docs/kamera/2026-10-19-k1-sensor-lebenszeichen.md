# K.1 – Sensor-Lebenszeichen (IMX355 Chip-ID per I²C)

Stand 2026-10-19. Ziel: Der Mainline-`imx355`-Treiber probt und **liest die Chip-ID** über
`hsi2c_2`. Beweist Energie + MCLK + I²C. Noch **kein** CSIS/Streaming.

## Risiko entschärft
- **MCLK ist modelliert:** `CLK_GOUT_CMU_CIS_CLK1` (`google,gs101.h` =165) in **CMU_TOP**
  (clk-gs101.c MUX/DIV/GATE); Mux-Parent 0 = **oscclk 24 MHz**. CMU_TOP ist immer an →
  **kein `pd_csis` für den Sensor-MCLK nötig** (pd_csis erst für K.2 CSIS).
- SLG51000-Reglertreiber in Mainline vorhanden (`slg51000-regulator`).
- `imx355`-Treiber braucht: Regler `avdd`/`dvdd`/`dovdd`, `clocks`-MCLK (24 MHz), `port/endpoint`
  mit `data-lanes` + `link-frequencies`. Er **berechnet** die erwartete link-freq aus
  ext_clk×PLL (24 MHz, 4 Lanes → **360000000**; 2 Lanes → 444000000) und gleicht gegen DT ab.

## Konkreter DT-Entwurf (gs101-oriole.dts)
```dts
/* hsi2c_7: Kamera-PMIC */
&hsi2c_7 {
    status = "okay";
    slg51000: pmic@75 {
        compatible = "dlg,slg51000";
        reg = <0x75>;
        /* dlg,cs-gpios / reg-init ggf. wie Android (op-mode=4) */
        regulators {
            slg51000_ldo1: ldo1 {
                regulator-name = "cam_ldo1_2v8";
                regulator-min-microvolt = <2800000>;
                regulator-max-microvolt = <2800000>;
            };
            /* weitere LDOs nach Bedarf */
        };
    };
};

/* Fixed-Platzhalter fuer die (vermutlich always-on) dvdd/dovdd – K.1-Annahme */
cam_dvdd: regulator-cam-dvdd  { compatible="regulator-fixed"; regulator-name="cam_dvdd_1v2";
    regulator-min-microvolt=<1200000>; regulator-max-microvolt=<1200000>; regulator-always-on; };
cam_dovdd: regulator-cam-dovdd{ compatible="regulator-fixed"; regulator-name="cam_dovdd_1v8";
    regulator-min-microvolt=<1800000>; regulator-max-microvolt=<1800000>; regulator-always-on; };

&hsi2c_2 {
    status = "okay";
    imx355: sensor@1a {
        compatible = "sony,imx355";
        reg = <0x1a>;
        clocks = <&cmu_top CLK_GOUT_CMU_CIS_CLK1>;
        assigned-clocks = <&cmu_top CLK_GOUT_CMU_CIS_CLK1>;
        assigned-clock-rates = <24000000>;     /* → oscclk-Parent, Div 1 (im Build prüfen) */
        reset-gpios = <&gpp4 2 GPIO_ACTIVE_HIGH>;
        avdd-supply  = <&slg51000_ldo1>;
        dvdd-supply  = <&cam_dvdd>;            /* K.1-Annahme: always-on */
        dovdd-supply = <&cam_dovdd>;
        pinctrl-names = "default";
        pinctrl-0 = <&sensor_mclk2_out>;       /* gpp5-0 FUNC_2 */
        port {
            imx355_ep: endpoint {
                data-lanes = <1 2 3 4>;
                link-frequencies = /bits/ 64 <360000000>;
                /* remote-endpoint erst K.2 (CSIS) */
            };
        };
    };
};
```

## Config (Kernelpaket)
`CONFIG_VIDEO_IMX355=m`, `CONFIG_REGULATOR_SLG51000=m` (dazu I2C-Exynos/HSI2C, V4L2-Core – meist schon an).

## Offene Annahmen (im Build/Test zu klären)
1. **dvdd/dovdd-Herkunft:** Android verdrahtet für IMX355 nur `ldo1` + Dummy → dvdd/dovdd wohl
   always-on System-Rails. K.1 nimmt Fixed-Platzhalter; antwortet der Sensor nicht, echte Rails suchen.
2. **assigned-clock-rates→oscclk:** ob 24 MHz sauber als oscclk-Parent gesetzt wird (sonst
   `assigned-clock-parents` auf oscclk explizit).
3. **Lane-Zahl 4** ist Annahme (für Chip-ID egal; link-freq 360 MHz passt dazu). Für K.2 bestätigen.
4. SLG51000 `reg-init`/`op-mode`/cs-gpios wie Android (`gs101-oriole-camera-pmic.dtsi`) ggf. nötig.

## Ablauf
1. Kernel-Zweig `k1-kamera` (auf e2-aoc-Basis, damit Audio erhalten bleibt) auf dem Baurechner:
   DT-Knoten + Config. Export als pmaports-Patch, pkgrel hoch.
2. Build (Baurechner), RAM-Boot (ersetzt den aktuellen E.2-RAM-Boot).
3. **Test:** `dmesg | grep imx355` → Probe + „IMX355 … chip id 0x0355"? `v4l2-ctl --list-devices`;
   bei Fehler: Regler/Takt/Reset einzeln prüfen (`/sys/kernel/debug/clk/gout_cmu_cis_clk1/clk_rate`,
   `regulator_summary`, GPIO).
4. Go/No-Go: Chip-ID gelesen → K.1 ✅, weiter K.2 (CSIS+D-PHY).
