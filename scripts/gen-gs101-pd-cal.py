#!/usr/bin/env python3
# Erzeugt drivers/pmdomain/samsung/exynos-pd-gs101-cal.h aus Androids
# flexpmu_cal_local_gs101.h (pmucal): je Energiedomäne die Liste der Register,
# die Android vor dem Aus sichert und nach dem An zurückschreibt (*_save),
# plus bedingte Schreibzugriffe vor dem Aus (tnr_off).
# Aufruf: gen-gs101-pd-cal.py <flexpmu_cal_local_gs101.h> > exynos-pd-gs101-cal.h
import re
import sys

# Domänen, die Linux über google,gs101-pd schaltet (embedded_g3d: leere Liste,
# eigene An/Aus-Folge in S.2.1 – bleibt außen vor)
DOMAENEN = ["dpu", "disp", "g2d", "mfc", "csis", "pdp", "dns", "g3aa", "ipp",
            "itp", "mcsc", "gdc", "tnr", "bo", "tpu"]
PMU = 0x17460000
ZAHL = re.compile(r'^[0-9a-fA-Fx<>()|&~ ]+$')


def zahl(s):
    s = s.strip()
    if not ZAHL.match(s):
        raise SystemExit(f"kein Zahlenausdruck: {s!r}")
    return eval(s) & 0xffffffff


def eintraege(text):
    """Liefert die Argumentlisten aller PMUCAL_SEQ_DESC(...) in text."""
    pos = 0
    while True:
        i = text.find("PMUCAL_SEQ_DESC(", pos)
        if i < 0:
            return
        j = i + len("PMUCAL_SEQ_DESC(")
        tiefe, start, args = 1, j, []
        while tiefe:
            c = text[j]
            if c == '(':
                tiefe += 1
            elif c == ')':
                tiefe -= 1
                if not tiefe:
                    args.append(text[start:j])
            elif c == ',' and tiefe == 1:
                args.append(text[start:j])
                start = j + 1
            j += 1
        pos = j
        if len(args) != 10:
            raise SystemExit(f"unerwartete Argumentzahl: {args}")
        typ, name = args[0].strip(), args[1].strip().strip('"')
        yield (typ, name) + tuple(zahl(a) for a in args[2:])


def folge(quelle, name):
    m = re.search(r'struct pmucal_seq %s\[\] = \{(.*?)\n\};' % name, quelle, re.S)
    if not m:
        raise SystemExit(f"Folge {name} fehlt")
    return list(eintraege(m.group(1)))


def main():
    quelle = open(sys.argv[1]).read()
    out = []
    w = out.append
    w("/* SPDX-License-Identifier: GPL-2.0 */")
    w("/*")
    w(" * Erzeugt von scripts/gen-gs101-pd-cal.py aus Androids")
    w(" * cal-if/gs101/flexpmu_cal_local_gs101.h – nicht von Hand ändern.")
    w(" */")
    w("")
    tabelle = []
    for d in DOMAENEN:
        an, aus, save = folge(quelle, d + "_on"), folge(quelle, d + "_off"), folge(quelle, d + "_save")
        # An: CONFIGURATION = 1, auf STATUS warten – sonst passt der Treiber nicht
        if [e[0] for e in an] != ["PMUCAL_WRITE", "PMUCAL_WAIT"] or an[0][2] != PMU or an[0][5] != 1:
            raise SystemExit(f"{d}_on weicht ab")
        cfg = an[0][3]
        if an[1][3] != cfg + 4:
            raise SystemExit(f"{d}_on: STATUS nicht bei CONFIGURATION + 4")
        vor = aus[:-2]
        if [e[0] for e in aus[-2:]] != ["PMUCAL_WRITE", "PMUCAL_WAIT"] or aus[-2][3] != cfg or aus[-2][5] != 0:
            raise SystemExit(f"{d}_off weicht ab")
        if any(e[0] != "PMUCAL_COND_WRITE" for e in vor):
            raise SystemExit(f"{d}_off: unbekannter Schritt vor dem Aus")
        ops = []
        for typ, name, base, off, mask, value, cbase, coff, cmask, cvalue in save:
            if typ == "PMUCAL_READ":
                continue  # nur Debug-Auslesen (DBG_NFO_*)
            if typ == "PMUCAL_SAVE_RESTORE":
                ops.append(("GS101_CAL_SAVE_RESTORE", name, base + off, mask, 0, 0, 0, 0))
            elif typ in ("PMUCAL_CHECK_SKIP", "PMUCAL_WAIT"):
                if cbase and coff:
                    raise SystemExit(f"{d}_save: {typ} mit Bedingung nicht unterstützt")
                ops.append(("GS101_CAL_" + typ[len("PMUCAL_"):], name, base + off, mask, value, 0, 0, 0))
            else:
                raise SystemExit(f"{d}_save: unbekannter Typ {typ}")
        if ops:
            w(f"static const struct gs101_pd_cal_op gs101_cal_{d}_save[] = {{")
            for typ, name, pa, mask, value, cpa, cmask, cvalue in ops:
                w(f"\t{{ {typ}, 0x{pa:08x}, 0x{mask:08x}, 0x{value:08x}, 0, 0, 0 }}, /* {name} */")
            w("};")
            w("")
        if vor:
            w(f"static const struct gs101_pd_cal_op gs101_cal_{d}_pre_off[] = {{")
            for typ, name, base, off, mask, value, cbase, coff, cmask, cvalue in vor:
                w(f"\t{{ GS101_CAL_COND_WRITE, 0x{base + off:08x}, 0x{mask:08x}, 0x{value:08x}, 0x{cbase + coff:08x}, 0x{cmask:08x}, 0x{cvalue:08x} }}, /* {name} */")
            w("};")
            w("")
        tabelle.append((d, cfg, bool(ops), bool(vor)))
    w("static const struct gs101_pd_cal gs101_pd_cals[] = {")
    for d, cfg, hat_save, hat_vor in tabelle:
        s = f"gs101_cal_{d}_save, ARRAY_SIZE(gs101_cal_{d}_save)" if hat_save else "NULL, 0"
        v = f"gs101_cal_{d}_pre_off, ARRAY_SIZE(gs101_cal_{d}_pre_off)" if hat_vor else "NULL, 0"
        w(f"\t{{ 0x{cfg:04x}, {s}, {v} }}, /* {d} */")
    w("};")
    print("\n".join(out))


if __name__ == "__main__":
    main()
