#!/usr/bin/env python3
"""geraete-protokoll.py start | stopp | zeigen: schreibt auf dem Handy nebenbei mit, was angesteckt oder verbunden wird (#4, #5, #6, als root).

Ladegeräte mit Art, Spannung, Strom und Temperatur, USB-Geräte am Handy (Kopfhörer, Stick, Tastatur) und Bluetooth-Geräte. "zeigen" sagt zu jedem, ob es
zu den Erwartungen passt. Nur lesend. Schläft, solange nichts angesteckt ist, und weckt das Handy nie. Bluetooth-Adressen und Seriennummern werden nicht notiert.
"""
import glob
import json
import os
import re
import select
import socket
import subprocess
import sys
import time

W = os.environ.get("GERAETE_WURZEL", "")
DATEI = os.environ.get("GERAETE_DATEI", "/var/lib/geraete-protokoll/protokoll.jsonl")
KOPIE = "/usr/local/libexec/geraete-protokoll.py"
PS = W + "/sys/class/power_supply/"
ERWARTET = {        # Art: (kleinster Eingang in mA, kleinste Spannung in V)
    "USB-PD": (1500, 8.5), "Typ-C 3 A": (2500, 4.5), "Typ-C 1,5 A": (1400, 4.5), "USB-A-Netzteil (DCP)": (1400, 4.5),
    "Rechner, Ladeanschluss (CDP)": (1400, 4.5), "Rechner (SDP)": (400, 4.5)}


def lies(p, vorgabe=""):
    try:
        with open(p, errors="replace") as f:
            return f.read().strip()
    except OSError:
        return vorgabe


def sauber(t):
    """Namen kommen von fremden Geräten: keine Steuerzeichen ins Protokoll und ins Terminal"""
    return "".join(c if c.isprintable() else "?" for c in t)[:80]


def zahl(p):
    try:
        return int(lies(p))
    except ValueError:
        return 0


def gewaehlt(t):
    m = re.search(r"\[([^]]*)\]", t)
    return m[1] if m else t


def laden():
    """Stand des Ladens oder None ohne Netzteil"""
    t = (glob.glob(PS + "tcpm-source-psy-*") or [PS + "keins"])[0] + "/"
    b, c, a = PS + "usb/", PS + "max77759-charger/", PS + "max170xx_battery/"
    if zahl(t + "online") == 0 and zahl(b + "online") == 0:
        return None
    typc, bc, modus = gewaehlt(lies(t + "usb_type")), gewaehlt(lies(b + "usb_type")), lies(W + "/sys/class/typec/port0/power_operation_mode")
    if typc.startswith("PD") or modus == "usb_power_delivery":
        art = "USB-PD"
    elif modus in ("3.0A", "1.5A"):
        art = "Typ-C 3 A" if modus == "3.0A" else "Typ-C 1,5 A"
    else:
        art = {"DCP": "USB-A-Netzteil (DCP)", "CDP": "Rechner, Ladeanschluss (CDP)", "SDP": "Rechner (SDP)"}.get(bc, "unbekannt (%s, %s)" % (modus or "?", bc or "?"))
    return {"art": art, "V": round(zahl(t + "voltage_now") / 1e6, 1) or 5.0, "eingang": zahl(c + "input_current_limit") // 1000,
            "akku_mA": zahl(a + "current_now") // 1000, "%": zahl(a + "capacity"), "grad": zahl(a + "temp") / 10, "status": lies(a + "status")}


KLASSEN = {"01": "Ton", "03": "Eingabe", "08": "Speicher", "09": "Hub", "0e": "Kamera", "02": "Netz/Modem", "e0": "Funk"}


def usb():
    """angesteckte USB-Geräte (nicht die Hubs im Handy selbst)"""
    aus = {}
    for p in glob.glob(W + "/sys/bus/usb/devices/*-*"):
        n = os.path.basename(p)
        if ":" in n:
            continue
        k = sorted({KLASSEN.get(lies(i + "/bInterfaceClass"), "anderes") for i in glob.glob(p + "/" + n + ":*")})
        aus[n] = {"name": sauber((lies(p + "/manufacturer") + " " + lies(p + "/product")).strip()) or lies(p + "/idVendor") + ":" + lies(p + "/idProduct"),
                  "art": ", ".join(k), "tempo": lies(p + "/speed")}
    return aus


def bluetooth():
    try:
        r = subprocess.run(["bluetoothctl", "devices", "Connected"], capture_output=True, text=True, errors="replace", timeout=4).stdout
        aus = {}
        for z in r.split("\n"):
            m = re.match(r"Device (\S+) (.+)", z)
            if m:
                i = subprocess.run(["bluetoothctl", "info", m[1]], capture_output=True, text=True, errors="replace", timeout=4).stdout
                aus[m[2]] = {"name": sauber(m[2]), "art": sauber((re.findall(r"Icon: (.+)", i) or ["?"])[0]), "akku": (re.findall(r"Battery Percentage: .*\((\d+)\)", i) or [None])[0]}
        return aus
    except (OSError, subprocess.SubprocessError):
        return {}


class Mitschrift:
    def __init__(self, jetzt=time.time):
        self.jetzt, self.lade, self.offen = jetzt, None, {}

    def schreibe(self, e):
        os.makedirs(os.path.dirname(DATEI) or ".", exist_ok=True)
        with open(DATEI, "a") as f:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")

    def takt(self, l, geraete):
        """True, solange etwas angesteckt ist"""
        t = self.jetzt()
        if l:
            e = self.lade
            if e is None:
                e = self.lade = {"was": "laden", "von": t, "arten": [], "V": 0, "eingang": 0, "akku_mA": -99999, "%": [l["%"], l["%"]], "grad": [l["grad"], l["grad"]], "status": []}
            for k in ("V", "eingang", "akku_mA"):
                e[k] = max(e[k], l[k])
            e["bis"], e["%"][1], e["grad"] = t, l["%"], [min(e["grad"][0], l["grad"]), max(e["grad"][1], l["grad"])]
            for k, v in (("arten", l["art"]), ("status", l["status"])):
                if not e[k] or e[k][-1] != v:
                    e[k].append(v)
        elif self.lade:
            self.schreibe(self.lade)
            self.lade = None
        for k, g in geraete.items():
            if k not in self.offen:
                self.offen[k] = dict(g, von=t)
            self.offen[k].update(g, bis=t)
        for k in [k for k in self.offen if k not in geraete]:
            self.schreibe(self.offen.pop(k))
        return bool(l or geraete)


def urteil(e):
    s = e["bis"] - e["von"]
    if e["was"] != "laden":
        return True, ""
    if s < 10:
        return None, "zu kurz"
    art = e["arten"][-1]
    if art not in ERWARTET:
        return False, "Art nicht erkannt"
    ma, v = ERWARTET[art]
    voll = e["%"][1] >= 95 or "Full" in e["status"]
    if art == "USB-PD" and e["V"] < v and e["eingang"] >= 2500:
        return True, "die Quelle bot nur 5 V, wie viele Rechner"
    if e["V"] < v:
        return False, "nur %.1f V statt mindestens %.1f" % (e["V"], v)
    if e["eingang"] < ma:
        return False, "Eingang nur %d mA statt mindestens %d" % (e["eingang"], ma)
    if e["akku_mA"] < 100 and not voll and e["grad"][1] < 45:
        return False, "der Akku bekam höchstens %d mA" % e["akku_mA"]
    return True, "Akku voll" if voll else ""


def zeigen():
    try:
        with open(DATEI) as f:
            alle = [json.loads(z) for z in f if z.strip()]
    except OSError:
        print("Noch nichts mitgeschrieben.")
        return
    gesehen = set()
    for e in alle:
        gut, warum = urteil(e)
        z = "%s  %3d min  %s " % (time.strftime("%d.%m. %H:%M", time.localtime(e["von"])), (e["bis"] - e["von"]) / 60, {True: "gut   ", False: "PRÜFEN", None: "–     "}[gut])
        if e["was"] == "laden":
            z += "%s: %.1f V, Eingang %d mA, Akku höchstens %d mA, %d → %d %%, %.0f bis %.0f °C" % (" → ".join(e["arten"]), e["V"], e["eingang"], e["akku_mA"], *e["%"], *e["grad"])
            if gut:
                gesehen.add(e["arten"][-1])
        else:
            z += "%s: %s (%s)" % ({"usb": "USB", "bt": "Bluetooth"}[e["was"]], e["name"], e["art"])
            gesehen.add(e["was"] + " " + e["art"])
        print("".join(c if c.isprintable() else "?" for c in z + (" – " + warum if warum else "")))
    fehlt = [a for a in ("USB-A-Netzteil (DCP)", "USB-PD") if a not in gesehen]
    fehlt += [t for t, k in (("USB-C-Kopfhörer oder Wandler", "usb Ton"), ("USB-Stick", "usb Speicher"), ("USB-Tastatur", "usb Eingabe"), ("Bluetooth-Kopfhörer", "bt audio-"))
              if not any(k.split()[0] == g.split()[0] and k.split()[1] in g and not (k == "usb Eingabe" and "Ton" in g) for g in gesehen)]
    print("\nNoch nie gesehen: " + (", ".join(fehlt) or "nichts, alles war einmal dran"))


def lauf():
    s = socket.socket(socket.AF_NETLINK, socket.SOCK_DGRAM, 15)     # Meldungen des Kernels
    s.bind((0, 1))
    m, dran = Mitschrift(), True
    while True:
        r = select.select([s], [], [], 3 if dran else None)[0]
        if r:
            d = s.recv(65536)
            if not dran and not re.search(rb"SUBSYSTEM=(power_supply|usb|bluetooth|typec)\0", d):
                continue
            time.sleep(0.5)
            while select.select([s], [], [], 0)[0]:
                s.recv(65536)
        g = {"u" + k: dict(v, was="usb") for k, v in usb().items() if v["art"] != "Hub"}
        g.update({"b" + k: dict(v, was="bt") for k, v in bluetooth().items()})
        l = laden()
        m.takt(l, g)
        dran = bool(l or g)


def main():
    b = sys.argv[1] if len(sys.argv) > 1 else ""
    if b == "lauf":
        lauf()
    elif b == "start":
        # eine Kopie, die nur root ändern kann, in einem Dienst, der nur lesen darf
        subprocess.run(["install", "-D", "-o", "root", "-g", "root", "-m", "755", os.path.abspath(__file__), KOPIE], check=True)
        subprocess.run(["systemd-run", "--unit=geraete-protokoll", "--description=Ladegeräte und Geräte mitschreiben",
                        *("--property=" + x for x in ("Restart=on-failure", "StateDirectory=geraete-protokoll", "ProtectSystem=strict", "ProtectHome=yes", "PrivateTmp=yes",
                                                      "NoNewPrivileges=yes", "CapabilityBoundingSet=", "RestrictAddressFamilies=AF_UNIX AF_NETLINK")),
                        "/usr/bin/python3", "-I", KOPIE, "lauf"], check=True)
        print("Läuft bis zum Neustart oder bis: geraete-protokoll.py stopp")
    elif b == "stopp":
        subprocess.run(["systemctl", "stop", "geraete-protokoll"])
    elif b == "zeigen":
        zeigen()
    else:
        print(__doc__.split("\n")[0])
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
