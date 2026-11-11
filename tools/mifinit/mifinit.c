// SPDX-License-Identifier: GPL-2.0
/*
 * mifinit – Diagnosemodul Pixel 6 (S.2.3 Reststrom): holt die MIF-Einträge aus
 * Androids pmucal_lpm_init (flexpmu_cal_system_gs101.h) von Hand nach, die bei
 * uns nie laufen. Nur zum Testen, nicht für den Alltag.
 *
 *   insmod mifinit.ko was=0   nur lesen und ausgeben
 *   insmod mifinit.ko was=1   TCXO_DURATION (PMU 0x3CC8) = 0x66c
 *   insmod mifinit.ko was=2   SYSREG_MIF0..3: DRCG_EN = 0xffffffff, MEMCLK Bit 0 = 0
 *   insmod mifinit.ko was=3   beides
 *
 * Das Modul bleibt nicht geladen (init liefert -EAGAIN), die Werte bleiben.
 */
#include <linux/io.h>
#include <linux/module.h>
#include <linux/regmap.h>
#include <linux/soc/samsung/exynos-pmu.h>

#define TCXO_DURATION	0x3cc8
#define DRCG_EN		0x104
#define MEMCLK		0x108

static unsigned int was;
module_param(was, uint, 0444);

static const u32 sysreg_mif[] = { 0x20820000, 0x20920000, 0x20a20000, 0x20b20000 };

static int __init mifinit_init(void)
{
	struct regmap *pmu = exynos_get_pmu_regmap();
	unsigned int v = 0, n = 0, i;
	int ret;

	if (IS_ERR_OR_NULL(pmu))
		return -ENODEV;

	for (i = 0x3cb0; i <= TCXO_DURATION; i += 4)
		if (!regmap_read(pmu, i, &v))
			pr_info("mifinit: PMU 0x%04x = 0x%08x\n", i, v);
	if (was & 1) {
		ret = regmap_update_bits(pmu, TCXO_DURATION, 0xfffff, 0x66c);
		regmap_read(pmu, TCXO_DURATION, &n);
		pr_info("mifinit: TCXO_DURATION -> 0x%08x (ret %d)\n", n, ret);
	}

	for (i = 0; i < ARRAY_SIZE(sysreg_mif); i++) {
		void __iomem *va = ioremap(sysreg_mif[i], 0x1000);
		u32 d, m;

		if (!va)
			return -ENOMEM;
		d = readl(va + DRCG_EN);
		m = readl(va + MEMCLK);
		if (was & 2) {
			writel(0xffffffff, va + DRCG_EN);
			writel(m & ~1u, va + MEMCLK);
		}
		pr_info("mifinit: SYSREG_MIF%u DRCG_EN 0x%08x -> 0x%08x, MEMCLK 0x%08x -> 0x%08x\n",
			i, d, readl(va + DRCG_EN), m, readl(va + MEMCLK));
		iounmap(va);
	}
	return -EAGAIN;
}
module_init(mifinit_init);

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Pixel 6: MIF-Einträge aus Androids lpm_init nachholen (Diagnose)");
