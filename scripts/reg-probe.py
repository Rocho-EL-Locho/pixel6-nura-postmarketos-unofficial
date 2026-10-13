#!/usr/bin/env python3
# Liest einzelne Register (nur lesend, 32 Bit, ausgerichtet) über /dev/mem und
# sichert VOR und NACH jedem Zugriff eine Logzeile per fsync. Hängt das Gerät,
# zeigt die letzte „LESE“-Zeile ohne folgendes „=“ das schuldige Register.
# Phase 5d.2, Vorab-Messungen (Spec 5d, Abschnitt 6.2). Ausführen als root:
#   sudo python3 ~/reg-probe.py ~/reg-probe.log BLOCK [BLOCK ...]
# Blöcke: CMU_DISP, SYSREG_DISP, S2MPU_DPU0, S2MPU_DPU1, S2MPU_DPU2
# Nur Register, die laut Android-Quellen existieren und aus EL1 gelesen werden.
import mmap
import os
import sys

PAGE = 4096

# CMU_DISP (0x1C200000): nur die Register aus cal-if/gs101/cmucal-sfr.c,
# zuerst CONTROLLER_OPTION (liest Android in disp_save).
CMU_DISP = [
    ("DISP_CMU_DISP_CONTROLLER_OPTION", 0x0800),
    ("PLL_CON0_MUX_CLKCMU_DISP_BUS_USER", 0x0600),
    ("PLL_CON1_MUX_CLKCMU_DISP_BUS_USER", 0x0604),
    ("CLK_CON_DIV_DIV_CLK_DISP_BUSP", 0x1800),
] + [(f"CLK_CON_GAT_{o:#06x}", o) for o in range(0x2000, 0x2028, 4)] \
  + [(f"QCH_CON_{o:#06x}", o) for o in range(0x3004, 0x301C, 4)] \
  + [(f"DBG_NFO_QCH_CON_{o:#06x}", o) for o in range(0x7004, 0x701C, 4)]

# SYSREG_DISP (0x1C220000): DRCG_EN, MEMCLK (Android disp_save)
SYSREG_DISP = [("BUS_COMPONENT_DRCG_EN", 0x0104), ("MEMCLK", 0x0108)]

# S2MPU DPU0–2 (0x1C160000/0x1C170000/0x1C180000), v1.1 (VERSION 0x11000001).
# Nur die v1-Register, die am 2026-10-13 22:12 lesbar waren. NICHT lesen:
# NUM_CONTEXT 0x100 / CONTEXT_CFG_VALID_VID 0x104 (nur v2) – Lesen hängt das Gerät auf.
S2MPU = [
    ("VERSION", 0x0060), ("CTRL0", 0x0000), ("CTRL1", 0x0004), ("CFG", 0x0010),
    ("INFO", 0x0064), ("STATUS", 0x0068),
]

BLOCKS = {
    "CMU_DISP": (0x1C200000, CMU_DISP),
    "SYSREG_DISP": (0x1C220000, SYSREG_DISP),
    "S2MPU_DPU0": (0x1C160000, S2MPU),
    "S2MPU_DPU1": (0x1C170000, S2MPU),
    "S2MPU_DPU2": (0x1C180000, S2MPU),
}


def log(out, text):
    out.write(text + "\n")
    out.flush()
    os.fsync(out.fileno())


def read32(fd, addr):
    pbase = addr & ~(PAGE - 1)
    mm = mmap.mmap(fd, PAGE, mmap.MAP_SHARED, mmap.PROT_READ, offset=pbase)
    words = memoryview(mm).cast("I")  # 32-Bit-Zugriff
    val = words[(addr - pbase) // 4]
    words.release()
    mm.close()
    return val


def main():
    path, names = sys.argv[1], sys.argv[2:]
    for n in names:
        if n not in BLOCKS:
            sys.exit(f"unbekannter Block {n}, erlaubt: {' '.join(BLOCKS)}")
    fd = os.open("/dev/mem", os.O_RDONLY | os.O_SYNC)
    with open(path, "a") as out:
        for n in names:
            base, regs = BLOCKS[n]
            log(out, f"# BEGIN {n} 0x{base:08X}")
            for name, off in regs:
                log(out, f"LESE {n} {name} 0x{base + off:08X}")
                val = read32(fd, base + off)
                log(out, f"{n:14s} 0x{base + off:08X} +0x{off:04X} = 0x{val:08X}  {name}")
            log(out, f"# END {n}")
    os.close(fd)


main()
