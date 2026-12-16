#!/usr/bin/env python3
"""AT-Befehle an das Modem (Kanal umts_router): at.py [-t Sekunden] BEFEHL… (Telefonie M.2, als root)

Ziffernfolgen in IMEI-/IMSI-/ICCID-Länge werden unkenntlich gemacht. Keine Befehle,
die Kennungen schreiben (AT+EGMR, AT+GOOGSETNV …) – die lehnt das Skript ab.
"""
import os
import re
import select
import sys
import time

VERBOTEN = re.compile(r"EGMR|SETNV|NVRESET|FACTORY|WIPE|ERASE|IMEI\s*=|CGSN\s*=|\+CLCK|\+CPWD|\+CPIN\s*=|\+CPUK", re.I)
arg = sys.argv[1:]
warte = 3.0
if arg[:1] == ["-t"]:
    warte = float(arg[1])
    arg = arg[2:]
fd = os.open("/dev/umts_router", os.O_RDWR | os.O_NONBLOCK)


def lies(sek, bis_ende=True):
    puf, ende = b"", time.monotonic() + sek
    while time.monotonic() < ende:
        if select.select([fd], [], [], max(0, ende - time.monotonic()))[0]:
            try:
                d = os.read(fd, 4096)
            except BlockingIOError:
                continue
            if not d:
                time.sleep(0.05)
                continue
            puf += d
            if bis_ende and re.search(rb"(?:^|\r\n)(?:OK|ERROR|\+CM[ES] ERROR: [^\r]*)\r\n", puf):
                break
    return puf


alt = lies(0.2, False)
if alt:
    print("vorher:", repr(alt))
for b in arg:
    if VERBOTEN.search(b):
        print("abgelehnt:", b)
        continue
    t = time.monotonic()
    os.write(fd, b.encode() + b"\r")
    a = lies(warte).decode("utf-8", "replace")
    a = re.sub(r"(?<!\d)\d{14,20}(?!\d)", "<Kennung>", a)
    print("> %s   (%.0f ms)" % (b, (time.monotonic() - t) * 1000))
    for z in a.replace("\r", "\n").split("\n"):
        if z.strip() and z.strip() != b:
            print("   ", z)
