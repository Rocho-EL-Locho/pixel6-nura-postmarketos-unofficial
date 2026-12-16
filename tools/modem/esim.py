#!/usr/bin/env python3
"""eSIM-Verwaltung über das Modem: esim.py <lpac-Befehl…>, z. B. „chip info“, „profile list“ (als root, Modem ONLINE)

Brücke zwischen lpac und dem AT-Kanal umts_router über ein Pseudo-Terminal: Das Modem lehnt
lpacs Vorabfragen (AT+CCHO=? …) ab und nennt bei AT+CCHO nur die Kanalnummer. lpacs
stdio-Schnittstelle geht in 2.3.0 nicht (json_request: Rückgabewert verdreht).
Kennungen (EID, ICCID) werden unkenntlich gemacht (außer mit ESIM_KENNUNGEN=zeigen). Befehle, die den Chip
verändern (profile download/enable/disable/delete, chip purge …), nur mit ESIM_SCHREIBEN=ja.
"""
import json
import os
import re
import select
import subprocess
import sys
import threading
import time
import tty

LESEND = {("chip", "info"), ("profile", "list"), ("notification", "list"), ("version",), ("driver", "list")}
arg = sys.argv[1:]
if not arg:
    sys.exit(__doc__)
if tuple(arg[:2]) not in LESEND and tuple(arg[:1]) not in LESEND and os.environ.get("ESIM_SCHREIBEN") != "ja":
    sys.exit("abgelehnt: %s verändert den eSIM-Chip (ESIM_SCHREIBEN=ja)" % " ".join(arg[:2]))
fd = os.open("/dev/umts_router", os.O_RDWR | os.O_NONBLOCK)
kanal = None


def at(befehl, sek=30):
    while select.select([fd], [], [], 0.02)[0]:
        os.read(fd, 4096)
    os.write(fd, befehl.encode() + b"\r")
    puf, ende = b"", time.monotonic() + sek
    while time.monotonic() < ende:
        if select.select([fd], [], [], 0.5)[0]:
            puf += os.read(fd, 8192)
            if re.search(rb"\r\n(OK|ERROR|\+CM[ES] ERROR:[^\r]*)\r\n", puf):
                break
    ok = re.search(rb"\r\nOK\r\n", puf) is not None
    return ok, puf.decode("latin1")


def vermitteln(befehl):
    """Befehl von lpac → Antworttext, wie lpac ihn erwartet"""
    global kanal
    if befehl.endswith("=?"):
        return "OK"
    ok, t = at(befehl)
    if os.environ.get("ESIM_SPUR"):
        print("AT", befehl.split("=")[0], "→", "OK" if ok else "ERROR", len(t), "Zeichen", file=sys.stderr)
    if not ok:
        return "ERROR"
    if befehl.startswith("AT+CCHO"):  # das Modem antwortet nur mit der Nummer
        m = re.search(r"\r\n(?:\+CCHO:\s*)?(\d+)\r\n", t)
        if not m:
            return "ERROR"
        kanal = int(m[1])
        return "+CCHO: %d\r\nOK" % kanal
    if befehl.startswith("AT+CCHC"):
        kanal = None
        return "OK"
    if befehl.startswith("AT+CGLA"):
        m = re.search(r'\+CGLA:\s*(\d+)\s*,\s*"?([0-9A-Fa-f]+)', t)
        return '+CGLA: %s,"%s"\r\nOK' % (m[1], m[2]) if m else "ERROR"
    return "ERROR"


def maske(z):
    if os.environ.get("ESIM_KENNUNGEN") == "zeigen":
        return z
    return re.sub(r"(?<![0-9A-Za-z])\d{14,}F?(?![0-9A-Za-z])", "<Kennung>", z)


if not at("AT", 5)[0]:
    sys.exit("Modem antwortet nicht")
haupt, neben = os.openpty()
tty.setraw(neben)
p = subprocess.Popen(["lpac"] + arg, stdout=subprocess.PIPE, text=True,
                     env=dict(os.environ, LPAC_APDU="at", LPAC_APDU_AT_DEVICE=os.ttyname(neben), LPAC_HTTP="curl"))


def bedienen():
    rest = b""
    while True:
        try:
            rest += os.read(haupt, 4096)
        except OSError:
            return
        while b"\r\n" in rest:
            z, rest = rest.split(b"\r\n", 1)
            os.write(haupt, vermitteln(z.decode("latin1")).encode() + b"\r\n")


threading.Thread(target=bedienen, daemon=True).start()
try:
    for zeile in p.stdout:
        try:
            print(maske(json.dumps(json.loads(zeile), ensure_ascii=False, indent=1)))
        except ValueError:
            print(maske(zeile.rstrip()))
finally:
    p.wait()
    if kanal is not None:
        at("AT+CCHC=%d" % kanal)
sys.exit(p.returncode)
