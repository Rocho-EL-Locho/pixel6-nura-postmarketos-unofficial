#!/usr/bin/env python3
"""bt-durchsatz.py [MB]: Bluetooth-Durchsatz zwischen Handy und diesem Rechner in beide Richtungen (Vorgabe 2 MB), mit Prüfsumme.

Direkte L2CAP-Verbindung ohne Dateien. Handy und Rechner müssen vorher gekoppelt sein (sonst „Permission denied“, 2026-12-22). Noch nie
erfolgreich gelaufen. Der Rechner ist dafür kurz sichtbar. Für den Vergleich
von 3 und 4 Mbaud (Issue #15): dieselbe Lage der Geräte, je drei Läufe. HANDY=… überschreibt das SSH-Ziel."""
import hashlib
import os
import socket
import subprocess
import sys
import time

PSM, STUECK = 0x1003, 990
GEGENSTELLE = r'''
import hashlib, os, socket, sys, time
s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET, socket.BTPROTO_L2CAP)
s.settimeout(40); s.connect((sys.argv[1], %d)); n = int(sys.argv[2]); d = os.urandom(n)
t = time.monotonic()
for i in range(0, n, %d): s.send(d[i:i + %d])
a = s.recv(100).decode(); print("hin", a == hashlib.sha256(d).hexdigest(), n * 8 / (time.monotonic() - t) / 1e6)
h, g, t = hashlib.sha256(), 0, time.monotonic()
while g < n: b = s.recv(2000); h.update(b); g += len(b)
t = time.monotonic() - t; s.send(h.hexdigest().encode()); print("her", s.recv(100) == b"ok", n * 8 / t / 1e6); s.close()
''' % (PSM, STUECK, STUECK)


def main():
    n = int(float(sys.argv[1]) * 1e6) if len(sys.argv) > 1 else 2_000_000
    show = subprocess.run(["bluetoothctl", "show"], capture_output=True, text=True).stdout
    adresse, war = show.split()[1], "Discoverable: yes" in show
    s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_SEQPACKET, socket.BTPROTO_L2CAP)
    s.bind((socket.BDADDR_ANY, PSM))
    s.listen(1)
    s.settimeout(45)
    if not war:
        subprocess.run(["bluetoothctl", "discoverable", "on"], stdout=subprocess.DEVNULL)
    try:
        p = subprocess.Popen(["ssh", "-o", "ConnectTimeout=5", os.environ.get("HANDY", "user@172.16.42.1"), "python3 - %s %d" % (adresse, n)],
                             stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        p.stdin.write(GEGENSTELLE)
        p.stdin.close()
        try:
            c, _ = s.accept()
        except TimeoutError:
            p.kill()
            sys.exit("keine Verbindung: " + p.stderr.read()[-400:])
        c.settimeout(60)
        h, g = hashlib.sha256(), 0
        while g < n:
            b = c.recv(2000)
            if not b:
                sys.exit("Verbindung abgebrochen nach %d Byte" % g)
            h.update(b)
            g += len(b)
        c.send(h.hexdigest().encode())
        d = os.urandom(n)
        for i in range(0, n, STUECK):
            c.send(d[i:i + STUECK])
        c.send(b"ok" if c.recv(100).decode() == hashlib.sha256(d).hexdigest() else b"falsch")
        p.wait(20)
        for z in p.stdout.read().splitlines():
            r, gut, mbit = z.split()
            print("%s %5.2f Mbit/s  %s" % ("Handy sendet  " if r == "hin" else "Handy empfängt", float(mbit), "Prüfsumme gleich" if gut == "True" else "FALSCH"))
        time.sleep(0.5)
    finally:
        if not war:
            subprocess.run(["bluetoothctl", "discoverable", "off"], stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    main()
