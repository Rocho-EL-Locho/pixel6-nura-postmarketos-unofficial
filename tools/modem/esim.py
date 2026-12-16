#!/usr/bin/env python3
"""eSIM-Verwaltung über das Modem: esim.py <lpac-Befehl…>, z. B. „chip info“, „profile list“ (als root, Modem ONLINE)

Brücke zwischen lpac und dem AT-Kanal umts_router über ein Pseudo-Terminal: Das Modem lehnt
lpacs Vorabfragen (AT+CCHO=? …) ab und nennt bei AT+CCHO nur die Kanalnummer. lpacs
stdio-Schnittstelle geht in 2.3.0 nicht (json_request: Rückgabewert verdreht).
  esim.py abholen <Anbieter>   für diese EID hinterlegtes Profil suchen (SM-DS) und laden, aber nur, wenn
                               <Anbieter> in Name oder Anbieter des Profils steht und kein
                               Bestätigungscode nötig ist (braucht ESIM_SCHREIBEN=ja, WLAN; Funk aus)

lpac meldet dem Server bei jedem Fehler „Nutzer lehnt ab“; das kann das Profil endgültig verfallen
lassen. Die Brücke gibt CancelSession (BF41) deshalb nie an den Chip weiter.
Kennungen (EID, ICCID) werden unkenntlich gemacht (außer mit ESIM_KENNUNGEN=zeigen). Befehle, die den Chip
verändern (profile download/enable/disable/delete, chip purge …), nur mit ESIM_SCHREIBEN=ja.
"""
import base64
import json
import os
import re
import select
import subprocess
import sys
import tempfile
import threading
import time
import tty

LESEND = {("chip", "info"), ("profile", "list"), ("profile", "discovery"), ("notification", "list"), ("version",), ("driver", "list")}
arg = sys.argv[1:]
if not arg:
    sys.exit(__doc__)
if tuple(arg[:2]) not in LESEND and tuple(arg[:1]) not in LESEND and os.environ.get("ESIM_SCHREIBEN") != "ja":
    sys.exit("abgelehnt: %s verändert den eSIM-Chip (ESIM_SCHREIBEN=ja)" % " ".join(arg[:2]))
fd = os.open("/dev/umts_router", os.O_RDWR | os.O_NONBLOCK)
kanal = None


def at(befehl, sek=120):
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
    if befehl.startswith("AT+CGLA"):
        # Über AT+CSIM statt AT+CGLA: CGLA kürzt die Antwort auf rund 2000 Zeichen (die Ausweisung
        # des Chips ist länger), CSIM nicht. Der Kanal steht schon im ersten Byte des Befehls.
        a = befehl.split('"')[1]
        if a[10:14].upper() == "BF41":
            print("CancelSession zurückgehalten", file=sys.stderr)
            return "ERROR"
        ok, t = at('AT+CSIM=%d,"%s"' % (len(a), a))
        m = re.search(r'\+CSIM:\s*(\d+)\s*,\s*"?([0-9A-Fa-f]+)', t)
        if os.environ.get("ESIM_SPUR"):
            print("APDU", a[:10], len(a) // 2, "Byte →", len(m[2]) // 2 if m else None, "Byte, Status",
                  m[2][-4:] if m else t.split()[-1:], file=sys.stderr)
        if not ok or not m or len(m[2]) != int(m[1]):  # nie eine gekürzte Antwort weitergeben
            return "ERROR"
        return '+CGLA: %s,"%s"\r\nOK' % (m[1], m[2])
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
    return "ERROR"


def maske(z):
    if os.environ.get("ESIM_KENNUNGEN") == "zeigen":
        return z
    return re.sub(r"(?<![0-9A-Za-z])\d{14,}F?(?![0-9A-Za-z])", "<Kennung>", z)


def lpac(arg, zeile_fn, antwort=False, **umgebung):
    """lpac an einem Pseudo-Terminal betreiben; zeile_fn(dict|str, stdin) je Ausgabezeile"""
    haupt, neben = os.openpty()
    tty.setraw(neben)
    p = subprocess.Popen(["lpac"] + arg, stdout=subprocess.PIPE, stdin=subprocess.PIPE if antwort else None, text=True,
                         env=dict(os.environ, LPAC_APDU="at", LPAC_APDU_AT_DEVICE=os.ttyname(neben),
                                  LPAC_HTTP="curl", **umgebung), stderr=umgebung and SPUR or None)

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
                zeile_fn(json.loads(zeile), p.stdin)
            except ValueError:
                zeile_fn(zeile.rstrip(), p.stdin)
    finally:
        p.wait()
        if kanal is not None:
            at("AT+CCHC=%d" % kanal)
    return p.returncode


def zeigen(j, _=None):
    print(maske(j if isinstance(j, str) else json.dumps(j, ensure_ascii=False, indent=1)), flush=True)


def http_antworten():
    """JSON-Antworten aus lpacs HTTP-Protokoll (geheim, nur im Speicher)"""
    SPUR.flush()
    with open(SPUR.name) as f:
        for z in f:
            m = re.match(r"\[DEBUG\] \[HTTP\] \[RX\] rcode: \d+, data: (.*)", z)
            if m:
                try:
                    yield json.loads(m[1])
                except ValueError:
                    pass


def abholen(anbieter):
    if lpac(["profile", "discovery"], lambda j, _: None, LIBEUICC_DEBUG_HTTP="1"):
        sys.exit("Suche gescheitert")
    ev = [e for j in http_antworten() for e in j.get("eventEntries", [])]
    if len(ev) != 1:
        sys.exit("%d Profile hinterlegt, erwartet genau eins" % len(ev))
    print("hinterlegt auf", ev[0]["rspServerAddress"], flush=True)
    stand = {"weiter": False}

    def zeile(j, ein):
        if not isinstance(j, dict):
            return
        n = j["payload"]
        if n.get("message") == "es8p_meatadata_parse":
            d = n["data"]
            stand["name"] = "%s / %s" % (d.get("serviceProviderName"), d.get("profileName"))
            print("Profil:", maske(stand["name"]), "Klasse", d.get("profileClass"), flush=True)
        elif n.get("message") == "preview":
            s2 = [x["smdpSigned2"] for x in http_antworten() if "smdpSigned2" in x]
            # smdpSigned2 = SEQUENCE { [0] transactionId, ccRequiredFlag BOOLEAN, … }
            b = base64.b64decode(s2[-1]) if s2 else b""
            t = b.find(b"\x80", 2)
            flag = b[t + 2 + b[t + 1]:][:3] if t > 0 else b""
            print("Bestätigungscode nötig:", {b"\1\1\0": "nein", b"\1\1\xff": "ja"}.get(flag, "unklar"), flush=True)
            stand["weiter"] = flag == b"\1\1\0" and anbieter.lower() in stand.get("name", "").lower()
            print("→ laden" if stand["weiter"] else "→ nicht laden, Profil bleibt beim Anbieter bereit", flush=True)
            ein.write("y\n" if stand["weiter"] else "n\n")
            ein.flush()
        else:
            zeigen({"schritt": n.get("message"), "code": n.get("code"), "daten": n.get("data")} if j["type"] == "lpa"
                   else n.get("message"))

    return lpac(["profile", "download", "-p", "-s", ev[0]["rspServerAddress"], "-m", ev[0]["eventId"]], zeile,
                antwort=True, LIBEUICC_DEBUG_HTTP="1")


if not at("AT", 5)[0]:
    sys.exit("Modem antwortet nicht")
if arg[0] == "abholen":
    if len(arg) != 2:
        sys.exit(__doc__)
    with tempfile.NamedTemporaryFile("w+", dir="/run", prefix="esim-") as SPUR:  # 0600, enthält Geheimnisse
        sys.exit(abholen(arg[1]))
sys.exit(lpac(arg, zeigen))
