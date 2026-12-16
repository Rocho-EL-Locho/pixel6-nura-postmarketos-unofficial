#!/usr/bin/env python3
"""SIT-Protokoll des Modems (Kanal umts_ipc0), wie Androids libsitril (Telefonie M.3, als root)

  sit.py                     Dienst: Betreiberpaket setzen, Meldungen protokollieren, Befehle annehmen
  sit.py frage BEFEHL [ARG]  funk 0|1 · funkstand · sprache · daten · daten-erlauben 0|1 ·
                             apn NAME [PROTOKOLL BENUTZER KENNWORT] · sim · verbinden · trennen
                             verbinden: Datenverbindung mit dem zuletzt gesetzten APN, Schnittstelle rmnet0 mit
                             eigener Routentabelle 100 (nur für Programme, die an rmnet0 gebunden sind)

Nachricht (little endian): u8 Art (0 Anfrage, 1 Antwort, 2 Meldung), u8 0, u16 Nummer, u16 Länge
gesamt, bei Anfrage/Antwort u32 Kennzahl, u8 Fehler, u8 0; Daten ab 12 (Meldungen ab 8).
Quelle: libsitril.so, vendor.radio.protocol.sit.stream.so (docs/telefonie/2026-12-16-sit-protokoll.md).

Betreiberpaket: Nach dem Einlesen der SIM schickt das Modem 0x4602 (ICCID, IMSI, SPN …). Android
sucht in /vendor/firmware/carrierconfig/cfg.db das Paket und antwortet mit 0x4600 (Ordner, SHA-1 des
Manifests). Das Modem liest manifests/ und confseqs/ danach selbst über rfsd.
ICCID, IMSI und SMS stehen nie im Protokoll. SMS-Meldungen (0x01xx) werden roh nach
/var/lib/modem/sms/ gesichert, aber nicht bestätigt – das Netz stellt sie erneut zu.
"""
import ipaddress
import os
import select
import socket
import sqlite3
import struct
import subprocess
import sys
import time

SOCKEL = "/run/modem-sit.sock"
ORDNER = "/var/lib/modem/sms"
PFAD = b"/vendor/firmware/carrierconfig"  # wie das Modem ihn sieht (rfsd in der Umgebung)
CFG = "/var/lib/modem/root%s/cfg.db" % PFAD.decode()
REG = {0: "nicht angemeldet", 1: "angemeldet (Heimnetz)", 2: "sucht", 3: "abgelehnt", 4: "unbekannt", 5: "Roaming"}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def text(b):
    return b.split(b"\0")[0].decode("latin1")


def manifest(mccmnc, spn, gid1, gid2, imsi):
    """Paket wie CarrierConfigProvider: genaueste passende Zeile aus carrier_info"""
    db = sqlite3.connect("file:%s?mode=ro&immutable=1" % CFG, uri=True)
    best = None
    for cid, muster, zspn, zg1, zg2 in db.execute(
            "select carrier_id, imsi_prefix_xpattern, spn, gid1, gid2 from carrier_info where mccmnc=?", (mccmnc,)):
        passt = punkte = 0
        for wert, z, gewicht in ((imsi, muster, 8), (gid1, zg1, 4), (spn, zspn, 2), (gid2, zg2, 1)):
            z = z or "%"
            if z == "%":
                passt += 1
            elif wert and db.execute("select ? like ?", (wert[:len(z)] if gewicht in (1, 4) else wert, z)).fetchone()[0]:
                passt += 1
                punkte += gewicht
        if passt == 4 and (best is None or punkte > best[0]):
            h = db.execute("select confman from confmap where carrier_id=?", (str(cid),)).fetchone()
            if h:
                best = (punkte, cid, h[0])
    return best


class Sit:
    def __init__(self):
        self.fd = os.open("/dev/umts_ipc0", os.O_RDWR | os.O_NONBLOCK)
        self.nr = 0
        self.apn = self.cid = None

    def senden(self, mid, daten=b""):
        self.nr = (self.nr + 1) & 0x7FFFFFFF or 1
        os.write(self.fd, struct.pack("<BBHHIBB", 0, 0, mid, 12 + len(daten), self.nr, 0, 0) + daten)
        return self.nr

    def lesen(self, sek):
        if not select.select([self.fd], [], [], sek)[0]:
            return None
        b = os.read(self.fd, 0x10020)
        if len(b) < 8:
            return None
        art, _, mid, laenge = struct.unpack_from("<BBHH", b)
        if art == 2:
            self.meldung(mid, b)
            return None
        return (struct.unpack_from("<I", b, 6)[0], mid, b[10], b[12:]) if len(b) >= 12 else None

    def anfrage(self, mid, daten=b"", sek=30):
        n, ende = self.senden(mid, daten), time.monotonic() + sek
        while time.monotonic() < ende:
            r = self.lesen(0.5)
            if r and r[0] == n:
                return r[2], r[3]
            if r:
                log("Antwort 0x%04x ohne Frage, Fehler %d" % (r[1], r[2]))
        return None, b""

    def meldung(self, mid, b):
        if mid >> 8 == 1:
            pfad = "%s/sit-%04x-%d.bin" % (ORDNER, mid, time.time_ns())
            with open(pfad, "wb") as f:
                f.write(b)
                f.flush()
                os.fsync(f.fileno())
            log("SMS-Meldung 0x%04x gesichert, %d Byte" % (mid, len(b)))
        elif mid == 0x4602 and len(b) >= 0xB6:
            self.paket(b)
        elif mid >> 8 in (2, 3, 6, 0x46):  # SIM, Telefonbuch, Verbindungen (Adressen), Betreiberpaket: nie Inhalte
            log("Meldung 0x%04x, %d Byte%s" % (mid, len(b), ", Wert %d" % b[8] if mid >> 8 == 0x46 else ""))
        else:
            log("Meldung 0x%04x, %d Byte: %s" % (mid, len(b), b[8:32].hex() if mid >> 8 != 4 else "(Anruf)"))

    def paket(self, b):
        iccid, imsi = text(b[0x0C:0x21]), text(b[0x21:0x31]) or text(b[0x31:0x41])
        netz, spn = imsi[:3 + b[0x41]], text(b[0x42:0x53])
        rest = b[0x53:]
        log("SIM-Angaben: Netz %s, Anbieter %r, Länge %d, ICCID %d Stellen, weitere belegte Byte %d" %
            (netz, spn, len(b), len(iccid), sum(1 for x in rest if x)))
        m = manifest(netz, spn, "", "", imsi) if netz else None
        if not m or not iccid:
            log("kein Betreiberpaket")
            return
        h = bytes.fromhex(m[2])
        n = self.senden(0x4600, struct.pack("<I256sI256s", len(PFAD), PFAD, len(h), h))
        log("Betreiberpaket %s (Anbieter %s) gesetzt, Frage %d" % (m[2][:8], m[1], n))


def apn(a):
    name, prot = a[0], a[1] if len(a) > 1 else "IPV4V6"
    nutzer, kennwort = (a + ["", "", "", ""])[2:4]
    pdp = {"IP": 1, "IPV6": 2, "IPV4V6": 3}[prot]
    d = bytearray(0xFB)  # Versatz wie in der ganzen Nachricht
    d[12], d[13] = 1, 14  # cid, Funkart LTE
    d[14], d[15] = 0, 0   # Datenprofil (0 = Vorgabe), APN-Art (0 = Vorgabe)
    for v, w, n in ((16, name, 100), (117, nutzer, 49), (167, kennwort, 49)):
        w = w.encode()
        if len(w) > n:
            raise ValueError("zu lang")
        d[v:v + len(w)] = w
    d[217] = 3 if nutzer else 0  # PAP oder CHAP
    d[218] = d[248] = pdp
    return bytes(d[12:])


# Von außen darf über Mobilfunk nichts hereinkommen: Die Firewall von postmarketOS kennt nur wwan*,
# nicht rmnet*, und lässt SSH zu.
SCHUTZ = """table inet modem_schutz
delete table inet modem_schutz
table inet modem_schutz {
	chain input {
		type filter hook input priority filter - 10; policy accept;
		iifname != "rmnet*" accept
		ct state { established, related } accept
		icmpv6 type { packet-too-big, time-exceeded, destination-unreachable, nd-neighbor-solicit, nd-neighbor-advert, nd-router-advert } accept
		counter drop
	}
	chain forward {
		type filter hook forward priority filter - 10; policy accept;
		iifname "rmnet*" counter drop
		oifname "rmnet*" counter drop
	}
}
"""


def lauf(*a, ein=None):
    r = subprocess.run(a, input=ein, capture_output=True, text=True)
    if r.returncode:
        raise OSError("%s: %s" % (" ".join(a[:4]), r.stderr.strip()[:120]))


def netz_aus(dev="rmnet0"):
    for f in ("-4", "-6"):
        while subprocess.run(["ip", f, "rule", "del", "table", "100"], capture_output=True).returncode == 0:
            pass
        subprocess.run(["ip", f, "route", "flush", "table", "100"], capture_output=True)
    subprocess.run(["ip", "addr", "flush", "dev", dev], capture_output=True)
    subprocess.run(["ip", "link", "set", dev, "down"], capture_output=True)


def verbinden(s):
    if not s.apn:
        return "erst apn setzen"
    d = bytearray(0xF6)  # sit_pdp_setup_data_call_req, erste Fassung; bis 219 wie der Anmelde-APN
    d[12:220] = s.apn[:208]
    e, r = s.anfrage(0x600, bytes(d[12:]), 60)
    if e or len(r) < 0x84:
        return "Fehler %s, %d Byte" % (e, len(r))
    stand, cid, aktiv, art = struct.unpack_from("<HBBB", r)
    mtu = struct.unpack_from("<I", r, 0x7F)[0]
    if stand or not art:
        return "abgelehnt, Grund %d" % stand
    v4 = ipaddress.ip_address(r[5:9]) if art & 1 else None
    v6 = ipaddress.ip_address(r[9:25]) if art & 2 else None
    dns = []
    if r[0x19] & 1:
        dns += [ipaddress.ip_address(r[i:i + 4]) for i in (0x1A, 0x2E)]
    if r[0x19] & 2:
        dns += [ipaddress.ip_address(r[i:i + 16]) for i in (0x1E, 0x32)]
    dns = [str(x) for x in dns if not x.is_unspecified]
    dev = "rmnet%d" % (cid - 1)
    lauf("nft", "-f", "-", ein=SCHUTZ)
    netz_aus(dev)
    for k, w in (("forwarding", "0"), ("accept_ra", "0"), ("addr_gen_mode", "1")):
        try:
            with open("/proc/sys/net/ipv6/conf/%s/%s" % (dev, k), "w") as f:
                f.write(w)
        except OSError:
            pass
    lauf("ip", "link", "set", dev, "up", "mtu", str(mtu if 1280 <= mtu <= 1500 else 1500))
    for a, f, n in ((v4, "-4", 32), (v6, "-6", 64)):
        if a:
            lauf("ip", f, "addr", "add", "%s/%d" % (a, n), "dev", dev, "noprefixroute")
            lauf("ip", f, "route", "replace", "default", "dev", dev, "table", "100")
            lauf("ip", f, "rule", "add", "from", str(a), "table", "100", "priority", "100")
            lauf("ip", f, "rule", "add", "oif", dev, "table", "100", "priority", "101")
    s.cid = cid
    with open("/run/modem-dns", "w") as f:
        f.write("\n".join(dns) + "\n")
    return "verbunden: %s, cid %d, %s, MTU %d, %d DNS-Server" % (
        dev, cid, " und ".join(x for x, a in (("IPv4", v4), ("IPv6", v6)) if a), mtu, len(dns))


def trennen(s):
    e = s.anfrage(0x601, bytes([s.cid or 1, 0]))[0]
    netz_aus("rmnet%d" % ((s.cid or 1) - 1))
    s.cid = None
    return "Fehler %s" % e


def befehl(s, a):
    b, a = a[0], a[1:]
    if b == "funk":
        e, _ = s.anfrage(0x800, struct.pack("<IBB", 2 if a[0] == "1" else 1, 0, 0), 40)
    elif b == "funkstand":
        e, d = s.anfrage(0x801)
        return "Fehler %s, Stand %s" % (e, d.hex())
    elif b in ("sprache", "daten"):
        e, d = s.anfrage(0x700 if b == "sprache" else 0x701)
        if not d:
            return "Fehler %s" % e
        return "%s: %s, Ablehnung %d, Funkart %d (roh: Stand %d)" % (
            b, REG.get(d[0] % 10, "?"), d[1], d[2] if b == "sprache" else d[3], d[0])
    elif b == "daten-erlauben":
        e, _ = s.anfrage(0x710, bytes([a[0] == "1"]))
    elif b == "apn":
        s.apn = apn(a)
        e, _ = s.anfrage(0x603, s.apn)
    elif b == "verbinden":
        return verbinden(s)
    elif b == "trennen":
        return trennen(s)
    elif b == "sim":
        e, d = s.anfrage(0x200)
        return "Fehler %s, %d Byte" % (e, len(d))
    elif b == "roh":  # nur lesende Abfragen ohne Daten
        e, d = s.anfrage(int(a[0], 16))
        return "Fehler %s, %d Byte: %s" % (e, len(d), d[:64].hex())
    else:
        return "unbekannt"
    return "Fehler %s" % e


def dienst():
    os.umask(0o077)
    os.makedirs(ORDNER, exist_ok=True)
    s = Sit()
    t = time.localtime()
    log("Uhrzeit setzen: Fehler", s.anfrage(0x949, bytes([t.tm_year - 1900, t.tm_mon - 1, t.tm_mday, t.tm_hour, t.tm_min, t.tm_sec]), 5)[0])
    if os.path.exists(SOCKEL):
        os.unlink(SOCKEL)
    u = socket.socket(socket.AF_UNIX)
    u.bind(SOCKEL)
    u.listen(4)
    log("bereit")
    while True:
        r = select.select([s.fd, u], [], [])[0]
        if s.fd in r:
            a = s.lesen(0)
            if a:
                log("Antwort 0x%04x auf %d: Fehler %d" % (a[1], a[0], a[2]))
        if u in r:
            c, _ = u.accept()
            try:
                c.settimeout(5)
                z = c.makefile("r").readline().rstrip("\n").split("\t")
                c.settimeout(60)
                c.sendall((befehl(s, z) + "\n").encode())
            except (OSError, ValueError, IndexError, KeyError) as e:
                log("Befehl:", repr(e))
            c.close()


if sys.argv[1:2] == ["frage"]:
    c = socket.socket(socket.AF_UNIX)
    c.connect(SOCKEL)
    c.sendall("\t".join(sys.argv[2:]).encode() + b"\n")
    print(c.makefile().read().strip())
else:
    dienst()
