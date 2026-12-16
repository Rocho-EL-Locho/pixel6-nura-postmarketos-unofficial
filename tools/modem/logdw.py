#!/usr/bin/env python3
"""Androids liblog-Meldungen (Socket logdw) als Text ausgeben (Telefonie M.2).

  logdw.py <Socketpfad>

Ziffernfolgen in IMEI-/IMSI-/ICCID-Länge (14–20) werden unkenntlich gemacht:
Kennungen des Geräts und der SIM gehören in kein Protokoll.
"""
import os
import re
import socket
import struct
import sys
import time

ZIFFERN = re.compile(r"(?<!\d)\d{14,20}(?!\d)")
pfad = sys.argv[1]
try:
    os.unlink(pfad)
except FileNotFoundError:
    pass
s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
s.bind(pfad)
os.chmod(pfad, 0o666)
while True:
    d = s.recv(65536)
    if len(d) < 13:
        continue
    _, tid, sek, ns = struct.unpack_from("<BHII", d)
    prio = "?" * 2 + "VDIWEF"
    p = d[11]
    teile = d[12:].split(b"\0")
    tag = teile[0].decode("utf-8", "replace")
    text = teile[1].decode("utf-8", "replace") if len(teile) > 1 else ""
    for z in ZIFFERN.sub("<Kennung>", text).splitlines() or [""]:
        print("%s.%03d %5d %s %s: %s" % (time.strftime("%H:%M:%S", time.localtime(sek)),
              ns // 1000000, tid, prio[p] if p < len(prio) else "?", tag, z), flush=True)
