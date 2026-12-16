#!/usr/bin/env python3
"""Modem über cpif schalten und beobachten (Telefonie M.2, als root)

  cpctl.py stand              Zustand
  cpctl.py aus                Modem ausschalten
  cpctl.py srinfo [Sekunden]  Info-Bereich (Absturzmeldung des Modems) zeigen bzw. Änderungen mitschreiben

Ziffernfolgen in IMEI-/ICCID-Länge werden unkenntlich gemacht.
"""
import fcntl
import os
import re
import sys
import time

NAMEN = ["OFFLINE", "CRASH_RESET", "CRASH_EXIT", "BOOTING", "ONLINE", "NV_REBUILDING",
         "LOADER_DONE", "SIM_ATTACH", "SIM_DETACH", "CRASH_WATCHDOG"]


def io(nr):
    return (ord("o") << 8) | nr


fd = os.open("/dev/umts_boot0", os.O_RDWR)


def srinfo():
    b = bytearray(4 + 0x400)
    b[0:4] = (0x400).to_bytes(4, "little")
    fcntl.ioctl(fd, io(0x45), b, True)
    return bytes(b[4:4 + int.from_bytes(b[:4], "little")])


def zeige(d):
    d = re.sub(rb"(?<!\d)\d{14,20}(?!\d)", lambda m: b"#" * len(m[0]), d)
    for o in range(0, len(d), 16):
        z = d[o:o + 16]
        if any(z):
            print("%03x  %-47s  %s" % (o, " ".join("%02x" % x for x in z),
                  "".join(chr(x) if 32 <= x < 127 else "." for x in z)), flush=True)


was = sys.argv[1] if len(sys.argv) > 1 else "stand"
if was == "aus":
    print("POWER_OFF", fcntl.ioctl(fd, io(0x20)))
if was == "srinfo":
    ende = time.monotonic() + (float(sys.argv[2]) if len(sys.argv) > 2 else 0)
    alt = None
    while True:
        neu = srinfo()
        if neu != alt:
            print("--- %.3f" % time.clock_gettime(time.CLOCK_MONOTONIC))
            zeige(neu)
            alt = neu
        if time.monotonic() >= ende:
            break
        time.sleep(0.05)
else:
    s = fcntl.ioctl(fd, io(0x27))
    print("Zustand", s, NAMEN[s] if s < len(NAMEN) else "?")
