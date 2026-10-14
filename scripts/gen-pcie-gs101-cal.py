#!/usr/bin/env python3
# Erzeugt drivers/pci/controller/dwc/pcie-gs101-cal.c aus Googles
# pcie-exynos-gs101-rc-cal.c (kernel/google-modules/soc/gs, Zweig
# android-gs-raviole-6.1-android16, lokal quellen/soc/gs/…/dwc-whi/).
# Phase C.1, Spec docs/superpowers/specs/2026-10-14-pixel6-c1-pcie-link-design.md.
#
#   python3 -I scripts/gen-pcie-gs101-cal.py \
#       quellen/soc/gs/drivers/pci/controller/dwc-whi/pcie-exynos-gs101-rc-cal.c \
#       > linux/drivers/pci/controller/dwc/pcie-gs101-cal.c
#
# Übersetzt die Funktionen phy_all_pwrdn, phy_all_pwrdn_clear und
# pcie_phy_config Anweisung für Anweisung in Ablauf-Schritte, mit
# num_lanes = 1 (Android-Board-DT gs101-common.dtsi). Streng: Jede Zeile,
# die nicht erkannt wird, bricht mit Fehler ab – nichts wird geraten.
import ast
import re
import sys

FUNCS = [
    ("exynos_pcie_rc_phy_all_pwrdn", "gs101_pcie_phy_pwrdn"),
    ("exynos_pcie_rc_phy_all_pwrdn_clear", "gs101_pcie_phy_pwrdn_clear"),
    ("exynos_pcie_rc_pcie_phy_config", "gs101_pcie_phy_config"),
]

BASES = {  # Variablenname in der CAL → Bereich
    "phy_base_regs": "GS101_PCIE_RG_PHY",
    "exynos_pcie->phy_base": "GS101_PCIE_RG_PHY",
    "elbi_base_regs": "GS101_PCIE_RG_ELBI",
    "phy_pcs_base_regs": "GS101_PCIE_RG_PCS",
    "exynos_pcie->phy_pcs_base": "GS101_PCIE_RG_PCS",
}

NUM = r"(0x[0-9A-Fa-f]+|\d+)"
RE_W = re.compile(rf"^writel\({NUM},\s*([\w>-]+)\s*\+\s*{NUM}\);")
RE_R = re.compile(rf"^val = readl\(([\w>-]+)\s*\+\s*{NUM}\);")
RE_OR = re.compile(r"^val \|= (.+);")
RE_AND = re.compile(r"^val &= ~(.+);")
RE_WV = re.compile(rf"^writel\(val,\s*([\w>-]+)\s*\+\s*{NUM}\);")
RE_DELAY = re.compile(r"^(udelay|mdelay)\((\d+)\);")
IGNORE = re.compile(
    r"^(void __iomem \*|int num_lanes|u32 val;|u32 i;|"
    r"phy_base_regs \+= \(i \* 0x800\);|phy_base_regs = exynos_pcie->phy_base;|"
    r"pr_debug\(|dev_info\(|\{|\}|for \(i = 0; i < num_lanes; i\+\+\) \{)"
)


def ev(expr):
    """Wertet Bitausdrücke wie (1 << 4) | (1 << 5) aus – ohne eval():
    erlaubt sind nur Zahlen, << und |."""
    def walk(n):
        if isinstance(n, ast.Constant) and isinstance(n.value, int):
            return n.value
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.LShift):
            return walk(n.left) << walk(n.right)
        if isinstance(n, ast.BinOp) and isinstance(n.op, ast.BitOr):
            return walk(n.left) | walk(n.right)
        sys.exit(f"Ausdruck nicht erlaubt: {expr}")
    return walk(ast.parse(expr, mode="eval").body) & 0xFFFFFFFF


def body(src, name):
    m = re.search(rf"^void {name}\(.*?\)\n\{{\n(.*?)^\}}", src, re.S | re.M)
    if not m:
        sys.exit(f"Funktion {name} nicht gefunden")
    return m.group(1)


def strip_comments(text):
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"//.*", "", text)


def translate(text):
    ops, rmw = [], None
    lines = [l.strip() for l in strip_comments(text).splitlines()]
    lines = [l for l in lines if l]
    i = 0
    while i < len(lines):
        l = lines[i]
        i += 1
        if l.startswith("if (num_lanes == 2)"):  # 1 Lane: überspringen
            if l.endswith("{"):
                depth = 1
                while depth:
                    depth += lines[i].count("{") - lines[i].count("}")
                    i += 1
            else:
                i += 1
            continue
        if l.startswith("dev_info(") or l.startswith("pr_debug("):
            while not lines[i - 1].endswith(";"):
                i += 1
            continue
        if m := RE_W.match(l):
            ops.append(("W", BASES[m.group(2)], int(m.group(3), 0), 0xFFFFFFFF, int(m.group(1), 0)))
            continue
        if m := RE_R.match(l):
            rmw = [BASES[m.group(1)], int(m.group(2), 0), 0, 0]  # Bereich, off, setzen, löschen
            continue
        if rmw and (m := RE_OR.match(l)):
            v = ev(m.group(1))
            rmw[2] |= v
            rmw[3] &= ~v
            continue
        if rmw and (m := RE_AND.match(l)):
            v = ev(m.group(1))
            rmw[3] |= v
            rmw[2] &= ~v
            continue
        if rmw and (m := RE_WV.match(l)):
            if (BASES[m.group(1)], int(m.group(2), 0)) != (rmw[0], rmw[1]):
                sys.exit(f"RMW liest und schreibt verschiedene Register: {l}")
            ops.append(("RMW", rmw[0], rmw[1], rmw[2] | rmw[3], rmw[2]))
            rmw = None
            continue
        if m := RE_DELAY.match(l):
            us = int(m.group(2)) * (1000 if m.group(1) == "mdelay" else 1)
            ops.append(("D", None, 0, 0, us))
            continue
        if IGNORE.match(l):
            continue
        sys.exit(f"unbekannte Zeile: {l}")
    if rmw:
        sys.exit("RMW ohne Schreiben am Ende")
    return ops


def emit(cname, ops, out):
    out.append(f"static const struct gs101_pcie_op {cname}_ops[] = {{")
    for kind, rg, off, mask, val in ops:
        if kind == "W":
            out.append(f"\tGS101_PCIE_W({rg}, 0x{off:03X}, 0x{val:02X}),")
        elif kind == "RMW":
            out.append(f"\tGS101_PCIE_RMW({rg}, 0x{off:03X}, 0x{mask:X}, 0x{val:X}),")
        else:
            out.append(f"\tGS101_PCIE_DELAY({val}),")
    out.append("};")
    out.append(f"const struct gs101_pcie_seq {cname} = {{ {cname}_ops, ARRAY_SIZE({cname}_ops) }};")
    out.append("")


def main():
    src = open(sys.argv[1], encoding="utf-8").read()
    out = [
        "// SPDX-License-Identifier: GPL-2.0-only",
        "/*",
        " * PHY-Abläufe des gs101-PCIe-Kanals 1 (WLAN) als Daten. ERZEUGT von",
        " * scripts/gen-pcie-gs101-cal.py aus Googles pcie-exynos-gs101-rc-cal.c",
        " * (soc/gs, android-gs-raviole-6.1-android16), num_lanes = 1 – nicht von",
        " * Hand ändern, sondern neu erzeugen. Phase C.1.",
        " *",
        " * Lokal für das Pixel 6, nicht für upstream.",
        " */",
        "#include <linux/kernel.h>",
        "",
        '#include "pcie-gs101-seq.h"',
        "",
    ]
    for fn, cname in FUNCS:
        emit(cname, translate(body(src, fn)), out)
    sys.stdout.write("\n".join(out))


main()
