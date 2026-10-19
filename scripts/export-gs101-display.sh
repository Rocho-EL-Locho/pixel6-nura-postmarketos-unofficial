#!/bin/sh
# Exportiert die gs101-Anzeige-Änderungen aus dem Kernel-Arbeitsbaum linux/
# als pmaports-Patches 0006–0011 (Spec 5a, Abschnitt 4.1; 0009 Spec 5d, Abschnitt 3.1;
# 0010 Spec 5d.2, Abschnitt 3.2 (+ APM-Mux C.3); 0011 Spec C.1, Abschnitt 7, ab C.2 mit Kompatibilitätsschicht;
# 0012 Spec C.3, Bluetooth; 0013 Spec G.1, GPS-Treiber; 0014 Spec S.1, PMU im s2idle; 0015 S.1, RTC S2MPG10; 0016 S.1, EINT-Filter im s2idle;
# 0017 S.2.1 Stufe 2, GPU-Domänen mit CMU_G3D-Pflege – verworfen 2026-10-18, Diff leer → Datei entfällt; Stand auf Zweig s2.1-stufe2;
# 0018 E.1, Haptik CS40L25A (Googles cs40l2x); 0019 E.1, I2C-Zeitlimit aus der Länge). Leere Patches
# werden nicht geschrieben (abuild bricht an leeren Patches ab).
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"	# Repo-Wurzel (Baurechner ~/Projekte/Pixel6, x1 ~/Projekte/pixel6)
K="$R/linux"
P="$R/pmaports/device/testing/linux-postmarketos-gs101"

out() { # Datei Betreff Pfade…
	f="$P/$1"; s="$2"; shift 2
	d=$(git -C "$K" diff gs101-basis HEAD -- "$@")
	if [ -z "$d" ]; then rm -f "$f"; return; fi
	{
		printf 'From: Rocho-EL-Locho <222026832+Rocho-EL-Locho@users.noreply.github.com>\n'
		printf 'Subject: [PATCH] %s (lokal)\n\n' "$s"
		printf 'Lokal für das Pixel 6, nicht für upstream.\n\n'
		printf '%s\n' "$d"
	} > "$f"
	echo "$f: $(grep -c '^+' "$f") Zeilen +"
}

out 0006-drm-gs101-display.patch "drm/gs101: Anzeigetreiber DECON/DPP/DSIM" \
	drivers/gpu/drm/gs101 drivers/gpu/drm/Kconfig drivers/gpu/drm/Makefile
out 0007-drm-panel-samsung-s6e3fc3.patch "drm/panel: Samsung S6E3FC3 (Pixel 6)" \
	drivers/gpu/drm/panel
out 0008-dts-gs101-display.patch "arm64: dts: gs101: Anzeigekette, Panel, Energiedomänen und PCIe-Kanal 1 (WLAN)" \
	arch/arm64/boot/dts
out 0009-pmdomain-gs101.patch "pmdomain: samsung: gs101 mit TZPC-SMC (Linaro-Serie v8 von André Draszik, Patches 5–10)" \
	drivers/pmdomain
out 0010-clk-gs101-cmu-dpu-pm.patch "clk: samsung: gs101: CMU_DPU mit Runtime-PM (Phase 5d.2), APM-Mux-Felder wie CAL (Phase C.3)" \
	drivers/clk/samsung
out 0011-pci-gs101.patch "PCI: gs101: PCIe-Kanal 1 (WLAN), DesignWare-Glue (Phase C.1)" \
	drivers/pci/controller/dwc include/linux/exynos-pci-ctrl.h include/linux/exynos-pci-noti.h
out 0012-bluetooth-bcm4389.patch "Bluetooth: hci_bcm/btbcm: BCM4389C1 (Pixel 6) – Fast Download, Normalmodus, BD_ADDR aus /chosen (Phase C.3)" \
	drivers/bluetooth
out 0013-gps-bcm47765.patch "misc: bcm47765 – Googles GPS-Treiber (BCM4775x, BBD, PPS), an 7.3 angepasst (Phase G.1)" \
	drivers/misc
out 0014-soc-exynos-pmu-s2idle.patch "soc: samsung: exynos-pmu: CPU_INFORM/Weck-Freigabe auch im s2idle (Phase S.1)" \
	drivers/soc/samsung
out 0015-rtc-s5m-s2mpg10-udr.patch "rtc: s5m: S2MPG10 – Zeit/Wecker mit UDR-Flanke und 1 ms Wartezeit wie Android (Phase S.1)" \
	drivers/rtc
out 0016-pinctrl-gs101-s2idle-filter.patch "pinctrl: samsung: gs101 – im s2idle Digitalfilter behalten, sonst wecken die Tasten nicht (Phase S.1)" \
	drivers/pinctrl
out 0017-panfrost-gs101-pd.patch "drm/panfrost: gs101 – CMU_G3D/SYSREG_G3D für die GPU-Domänen sichern und zurückschreiben (S.2.1)" \
	drivers/gpu/drm/panfrost
out 0018-input-cs40l2x-haptics.patch "Input: cs40l2x – Googles Haptik-Treiber CS40L25A (Pixel 6) (Phase E.1)" \
	drivers/input/misc include/linux/mfd/cs40l2x.h include/linux/mfd/cs40l25-wavetable.h include/linux/platform_data/cs40l2x.h
out 0019-i2c-exynos5-zeitlimit.patch "i2c: exynos5: Zeitlimit aus der Nachrichtenlänge wie Android (Phase E.1)" \
	drivers/i2c
out 0020-trusty-7.3.patch "trusty: Googles GPL-Trusty-Transport auf 7.3 (AoC-Start über hwmgr, Phase E.2)" \
	drivers/trusty drivers/Kconfig drivers/Makefile include/linux/trusty include/uapi/linux/trusty
out 0021-soc-google-aoc.patch "soc: google: aoc – AoC-Treiber (gm-aoc) auf 7.3 + GSA-Shim (Phase E.2)" \
	drivers/soc/google drivers/soc/Kconfig drivers/soc/Makefile \
	include/soc/google include/linux/gsa/gsa_aoc.h \
	include/linux/platform_data/sscoredump.h include/linux/samsung-dma-heap.h include/dt-bindings/sound/google-aoc.h
