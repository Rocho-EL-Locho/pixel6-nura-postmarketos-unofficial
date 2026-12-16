#!/usr/bin/env python3
"""usf.py: mit dem Sensor-Teil (USF) der AoC-Firmware reden wie Androids Sensor-HAL (sensors.usf.so / libusf.so).

  sudo python3 usf.py stand                           Registry geladen? Wie viele Sensoren?
  sudo python3 usf.py reg [PFAD]                      Registry-Knoten samt Unterknoten zeigen (Vorgabe /)
  sudo python3 usf.py laden DATEI|ORDNER [--fertig]   Registry-Skript(e) wie das HAL laden, mit --fertig danach / loaded=1
       python3 usf.py pruefen DATEI|ORDNER            nur zeigen, was geladen würde (ohne AoC)
  sudo python3 usf.py fertig                          nur / loaded=1 setzen
  sudo python3 usf.py sensoren                        Sensorliste
  sudo python3 usf.py messen SENSOR [--rate 5] [--zeit 3] [--wecken]     SENSOR = Nummer (Handle) oder Typname

Touch-Schutz: „laden“ lässt /dev/ftm5 und /tbn weg und schaltet die Touch-Gesten in /vsc aus, weil unserem Kernel das
Gegenstück zur Bus-Übergabe fehlt. Nur mit --mit-touch wird das Skript unverändert geladen.
Protokoll und Belege: docs/e/2026-12-15-sensoren-usf-protokoll.md. Prüfung gegen Googles Code: abgleich/abgleich.sh.
"""
import argparse
import os
import re
import select
import struct
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from flach import Bauer, Fehler, Tabelle  # noqa: E402

GERAET = "/dev/acd-com.google.usf"
GERAET_NW = GERAET + ".non_wake_up"
MAX_NACHRICHT = 0x3F4                     # EfwTransportClient: 1012 Byte, größere werden zerlegt

# Hüllen (UsfMsg Feld 0)
ANFRAGE, ANTWORT, FRAGMENT, STAPEL, EREIGNIS, MESSWERTE = 1, 2, 3, 4, 5, 9
# Anfragen (UsfMsgReq Feld 0)
ECHO, GET_SERVER, SENSOR_INFO, SENSOR_LISTE = 1, 3, 4, 5
START, STOPP, NEU_EINSTELLEN, ZEIT_ABGLEICH, LEEREN = 8, 9, 10, 0xB, 0xE
REG_LESEN, REG_SETZEN, REG_LOESCHEN, REG_SKRIPT, ZEIT, REG_ALS_SKRIPT = 0x15, 0x16, 0x17, 0x18, 0x19, 0x1B

SERVER_VERWALTER = 1                      # fester Handle des Servers, der die übrigen nach UUID nennt
UUID_REGISTRY = bytes.fromhex("d76a14cc264deea1c6406f8b461682c0")
UUID_SENSOREN = bytes.fromhex("6b31cbf0744a14a1d4e8ae8a3e09fc4d")
UUID_ZEIT = bytes.fromhex("8bb81b18254c299f0a45deb4d8cbc541")

FORTLAUFEND, BEI_AENDERUNG, EINMALIG = 1, 2, 3
FEHLER = {2: "allgemeiner Fehler", 5: "fehlerhafte Nachricht", 6: "kein Speicher", 7: "nicht gefunden",
          8: "nicht unterstützt", 0xB: "nicht bereit", 0xE: "Ein-/Ausgabefehler", 0xF: "ungültige Angabe",
          0x13: "schon vorhanden"}

# UsfSensorType (sensors.usf.so, usf::Sensor::GetDescription; 0x24, 0x36, 0x42, 0x46 aus der Sensorliste des Handys)
TYPEN = {1: "accelerometer", 2: "gyroscope", 3: "proximity", 4: "pressure", 5: "pressure temperature",
         6: "magnetometer", 8: "IMU temperature", 9: "ambient light", 0xA: "color", 0xB: "camera vsync",
         0xC: "spectral", 0xD: "flicker", 0xE: "binned brightness", 0xF: "camera lift", 0x10: "device orientation",
         0x11: "device pickup", 0x12: "double twist", 0x13: "front camera light", 0x14: "game rotation vector",
         0x15: "geomagnetic rotation vector", 0x16: "gravity", 0x17: "linear acceleration", 0x18: "orientation",
         0x19: "proximity gated single tap", 0x1A: "proximity gated double tap", 0x1B: "rotation vector",
         0x1C: "significant motion", 0x1D: "step detector", 0x1E: "step counter", 0x1F: "tilt detector",
         0x20: "motion detect", 0x21: "stationary detect", 0x22: "touch gesture", 0x23: "counter",
         0x24: "proximity temperature", 0x36: "ambient light raw", 0x42: "free fall", 0x46: "motion state",
         0x2E: "rear light", 0x30: "auto brightness", 0x33: "proximity gated long press", 0x34: "quick pickup",
         0x44: "proximity for AAD", 0x45: "proximity for voice-calls"}
# Meldemodus je Typ aus Androids HAL (…Sensor::PopulateHalSensorInfo, Sensor::Init); alles andere fortlaufend
BEI_AENDERUNG_TYPEN = {3, 9, 0xA, 0xB, 0xE, 0x10, 0x12, 0x1D, 0x1E, 0x1F, 0x2D, 0x30, 0x35, 0x44, 0x45, 0x52}
EINMALIG_TYPEN = {0xF, 0x11, 0x19, 0x1A, 0x1C, 0x20, 0x21, 0x22, 0x33, 0x34, 0x37, 0x64}


class UsfFehler(RuntimeError):
    def __init__(self, was, nr=None):
        super().__init__(was if nr is None else "%s: Fehler %d (%s)" % (was, nr, FEHLER.get(nr, "unbekannt")))
        self.nr = nr


# --- Nachrichten bauen --------------------------------------------------------------------------------------------
def huelle(art, inhalt):
    b = Bauer()
    v = b.bytes(inhalt)
    return b.fertig(b.tabelle([(1, "o", v), (0, "i", art)]))


def anfrage(typ, nr, handle, nutzlast=None):
    """UsfMsgReq in einer Hülle; Feldfolge wie UsfReq::SetData/Finish (gleiche Bytes wie libusf)."""
    b = Bauer()
    v = None if nutzlast is None else b.bytes(nutzlast)
    return huelle(ANFRAGE, b.fertig(b.tabelle([(3, "o", v), (1, "i", nr), (0, "i", typ), (2, "i", handle)])))


def zerlegen(nachricht, grenze=MAX_NACHRICHT):
    """Nachrichten über der Grenze in Fragmente aufteilen (UsfTransport::SendFragmentedMsg)."""
    if len(nachricht) <= grenze:
        return [nachricht]

    def stueck(ort, daten):
        b = Bauer()
        v = b.bytes(daten)
        return huelle(FRAGMENT, b.fertig(b.tabelle(
            [(3, "o", v), (0, "i", 1), (1, "i", len(nachricht)), (2, "i", ort or None)])))

    # Aufschlag = Größe mit 1 Byte Inhalt und allen Feldern, wie frag_msg_overhead in UsfTransportMgr::Init
    breite = grenze - ((len(stueck(1, b"\0")) - 1) // 4 * 4 + 4)
    return [stueck(o, nachricht[o:o + breite]) for o in range(0, len(nachricht), breite)]


def mit_vektor(daten):
    b = Bauer()
    v = b.bytes(daten)
    return b.fertig(b.tabelle([(0, "o", v)]))


def mit_text(s):
    return mit_vektor(s.encode() + b"\0")


def mit_zahl(z):
    b = Bauer()
    return b.fertig(b.tabelle([(0, "I", z)]))


def reg_setzen(pfad, werte):
    b = Bauer()
    p = b.text(pfad)
    paare = []
    for name, wert in werte.items():
        n, w = b.text(name), b.text(str(wert))
        paare.append(b.tabelle([(0, "o", n), (1, "o", w)]))
    v = b.verweise(paare) if paare else None
    return b.fertig(b.tabelle([(0, "o", p), (1, "o", v)]))


def reg_skript(text, cdt=0, mlb=0):
    b = Bauer()
    v = b.text(text)
    return b.fertig(b.tabelle([(0, "o", v), (1, "I", cdt or None), (2, "I", mlb or None)]))


def start(modus, periode_ns, latenz_ns=0, nicht_wecken=True, kunde=1, stufe=3, src=False, passiv=False,
          android_zeit=False):
    """StartSamplingReq. modus: 1 fortlaufend, 2 bei Änderung, 3 einmalig (0 lehnt der AoC ab). src = Ratenumrechnung im
    AoC, stufe = Aufbereitung: -1 roh, 0 Werkskalibrierung, 1 Umgebung, 2 Laufzeit-Kalibrierung, 3 alles."""
    b = Bauer()
    return b.fertig(b.tabelle([
        (0, "i", modus), (1, "q", periode_ns), (2, "q", latenz_ns or None), (3, "B", src or None),
        (4, "B", passiv or None), (5, "B", nicht_wecken or None), (9, "i", None if stufe == 3 else stufe),
        (10, "q", kunde), (11, "B", android_zeit or None)]))


# --- Antworten lesen ----------------------------------------------------------------------------------------------
def sensor_info(handle, t):
    """SensorInfoResp; Bedeutung der Felder aus UsfSensor::ProcessSensorInfoReq und SensorHal::GetUsfSensorInfo."""
    return {"handle": handle, "name": t.text(0), "typ": t.zahl(1, "i"), "bereich": t.zahl(2, "f"),
            "min_periode_ns": t.zahl(3, "q"), "fifo": t.zahl(4, "i"), "max_periode_ns": t.zahl(6, "q"),
            "hersteller": t.text(7), "src": bool(t.zahl(8, "B")), "aufloesung": t.zahl(9, "f"), "pfad": t.text(10),
            "nr": t.zahl(11, "i"), "versteckt": bool(t.zahl(13, "B"))}


def messwerte(roh):
    """Art-9-Nachricht → (Kunde, Abo, Typ, [(Zeit ns, Genauigkeit, (Werte…))]); nur Format 1 (kompakt)."""
    if len(roh) < 16:
        raise Fehler("Messwert-Nachricht zu kurz")
    fmt, kunde, abo, kopf = struct.unpack_from("<4I", roh)
    if fmt != 1:
        raise Fehler("Messwert-Format %d nicht unterstützt" % fmt)
    breite, anzahl, typ = kopf >> 26, kopf >> 16 & 0x3FF, kopf & 0xFFFF
    if len(roh) < 16 + anzahl * (8 + 4 * breite):
        raise Fehler("Messwert-Nachricht abgeschnitten")
    aus = []
    for i in range(anzahl):
        o = 16 + i * (8 + 4 * breite)
        z = struct.unpack_from("<Q", roh, o)[0]
        aus.append((z & (1 << 60) - 1, z >> 60, struct.unpack_from("<%df" % breite, roh, o + 8)))
    return kunde, abo, typ, aus


class Zusammensetzer:
    """Fragmente eines Kanals wieder zusammenfügen (UsfMsgReassembler)."""

    def __init__(self):
        self.soll, self.teile = 0, b""

    def dazu(self, t):
        ort, daten = t.zahl(2, "i"), t.bytes(3) or b""
        if ort == 0:
            self.soll, self.teile = t.zahl(1, "i"), b""
        if ort != len(self.teile) or ort + len(daten) > self.soll:
            raise Fehler("Fragment passt nicht (Ort %d, erwartet %d)" % (ort, len(self.teile)))
        self.teile += daten
        return self.teile if len(self.teile) == self.soll else None


# --- Verbindung ---------------------------------------------------------------------------------------------------
class AocKanal:
    """Beide Zeichengeräte wie EfwTransportClient; je read()/write() genau eine Nachricht. Beide müssen gelesen werden,
    sonst sperrt der Kanaltreiber den Kanal (AOCC_CMD_BLOCK_CHANNEL).

    aoc_channel_dev zählt in beiden Rückgaben seine 4 Byte Kanalnummer mit: write() meldet 4 Byte zu viel, read() hängt
    4 bedeutungslose Byte an. Beides stört nicht (FlatBuffers lesen nur über ihre Verweise, libusf prüft ebenso nur
    auf „weniger als geschickt“)."""

    def __init__(self):
        self.fd = []
        try:
            for g in (GERAET, GERAET_NW):
                self.fd.append(os.open(g, os.O_RDWR | os.O_NONBLOCK))
        except OSError as e:
            self.zu()
            raise UsfFehler("%s lässt sich nicht öffnen (%s)" % (g, e.strerror)) from e

    def sende(self, n, nicht_wecken=False):
        ende = time.monotonic() + 2
        while True:
            try:
                if os.write(self.fd[nicht_wecken], n) < len(n):
                    raise UsfFehler("Nachricht nur teilweise geschrieben")
                return
            except BlockingIOError:
                if time.monotonic() > ende:
                    raise UsfFehler("AoC nimmt seit 2 s keine Nachricht an") from None
                time.sleep(0.002)

    def lies(self, frist):
        """Liste von (Kanalnummer, Nachricht), leer bei Zeitablauf."""
        bereit = select.select(self.fd, [], [], max(0, frist))[0]
        aus = []
        for fd in bereit:
            try:
                d = os.read(fd, 4096)
            except BlockingIOError:
                continue
            except OSError as e:
                raise UsfFehler("Verbindung zum AoC verloren (%s)" % e.strerror) from e
            if d:
                aus.append((self.fd.index(fd), d))
        return aus

    def zu(self):
        for fd in self.fd:
            os.close(fd)
        self.fd = []


class Klient:
    def __init__(self, kanal):
        self.k = kanal
        self.nr = 0
        self.teile = {}
        self.antworten = {}
        self.werte = []             # noch nicht abgeholte Messwert-Nachrichten
        self.ereignisse = []
        self.handles = {}

    def _auswerten(self, kanal, n):
        t = Tabelle(n)
        art, inhalt = t.zahl(0, "i"), t.bytes(1) or b""
        if art == ANTWORT:
            a = Tabelle(inhalt)
            self.antworten[a.zahl(1, "i")] = (a.zahl(0, "i"), a.zahl(2, "i"), a.bytes(3))
        elif art == MESSWERTE:
            self.werte.append(messwerte(inhalt))
        elif art == EREIGNIS:
            e = Tabelle(inhalt)
            self.ereignisse.append((e.zahl(0, "i"), e.bytes(1)))
        elif art == FRAGMENT:
            ganz = self.teile.setdefault(kanal, Zusammensetzer()).dazu(Tabelle(inhalt))
            if ganz is not None:
                self._auswerten(kanal, ganz)
        elif art == STAPEL:
            for e in Tabelle(inhalt).tabellen(0):
                if e.bytes(0):
                    self._auswerten(kanal, e.bytes(0))

    def empfangen(self, frist):
        """Eintreffende Nachrichten verarbeiten; False, wenn bis zum Ablauf nichts kam."""
        stapel = self.k.lies(frist)
        for kanal, n in stapel:
            try:
                self._auswerten(kanal, n)
            except Fehler as e:
                print("usf: unlesbare Nachricht verworfen: %s (%s…)" % (e, n[:24].hex()), file=sys.stderr)
        return bool(stapel)

    def frage(self, typ, handle, nutzlast=None, nicht_wecken=False, frist=5.0, was=None):
        self.nr += 1
        nr = self.nr
        for teil in zerlegen(anfrage(typ, nr, handle, nutzlast)):
            self.k.sende(teil, nicht_wecken)
        ende = time.monotonic() + frist
        while nr not in self.antworten:
            rest = ende - time.monotonic()
            if rest <= 0:
                raise UsfFehler("%s: keine Antwort nach %g s" % (was or "Anfrage 0x%x" % typ, frist))
            self.empfangen(rest)
        _, fehler, daten = self.antworten.pop(nr)
        if fehler:
            raise UsfFehler(was or "Anfrage 0x%x" % typ, fehler)
        return Tabelle(daten) if daten else None

    def server(self, uuid):
        if uuid not in self.handles:
            t = self.frage(GET_SERVER, SERVER_VERWALTER, mit_vektor(uuid), was="Server %s" % uuid.hex()[:8])
            self.handles[uuid] = t.zahl(0, "I")
        return self.handles[uuid]

    # --- Registry
    def reg_lesen(self, pfad):
        t = self.frage(REG_LESEN, self.server(UUID_REGISTRY), mit_text(pfad), was="Registry %s lesen" % pfad)
        return ({p.text(0): p.text(1) for p in t.tabellen(0)}, [k.text(0) for k in t.tabellen(1)]) if t else ({}, [])

    def reg_setzen(self, pfad, **werte):
        self.frage(REG_SETZEN, self.server(UUID_REGISTRY), reg_setzen(pfad, werte), was="Registry %s setzen" % pfad)

    def reg_skript(self, text, cdt, mlb):
        self.frage(REG_SKRIPT, self.server(UUID_REGISTRY), reg_skript(text, cdt, mlb), was="Registry-Skript laden")

    def geladen(self):
        return self.reg_lesen("/")[0].get("loaded", "0") not in ("0", "")

    # --- Sensoren
    def sensoren(self):
        t = self.frage(SENSOR_LISTE, self.server(UUID_SENSOREN), was="Sensorliste")
        return [sensor_info(h, self.frage(SENSOR_INFO, h, was="Sensor %d" % h)) for h in (t.u32s(0) if t else [])]

    def starten(self, handle, modus, periode_ns, nicht_wecken=True, **mehr):
        t = self.frage(START, handle, start(modus, periode_ns, nicht_wecken=nicht_wecken, **mehr), nicht_wecken,
                       was="Sensor %d starten" % handle)
        return t.zahl(0, "I") if t else 0

    def stoppen(self, handle, abo, nicht_wecken=True):
        self.frage(STOPP, handle, mit_zahl(abo), nicht_wecken, was="Sensor %d stoppen" % handle)


# --- Registry-Skripte ---------------------------------------------------------------------------------------------
BAUM = "/sys/firmware/devicetree/base/chosen"


def geraetekennung(baum=BAUM):
    """(CDT, MLB) wie UsfRegistryStoreFile::GetDevCdtInfo/GetDevMlbInfo; fehlende Dateien zählen als 0."""
    def cdt(name):
        try:
            with open("%s/plat/%s" % (baum, name), "rb") as f:
                return int.from_bytes(f.read(4), "big")
        except OSError:
            return 0
    w = [cdt(n) for n in ("product", "stage", "major", "minor", "variant")]
    mlb = 0
    try:
        with open("%s/config/pcbcfg" % baum, "rb") as f:
            m = re.match(rb"MLB-?(0x[0-9a-fA-F]+|\d+)", f.read())
            mlb = int(m[1], 0) if m else 0
    except OSError:
        pass
    return w[0] << 16 | w[1] << 12 | w[2] << 8 | w[3] << 4 | w[4], mlb


def passt(text, cdt, mlb):
    """Filterzeilen (?+ ?- &+ &-) wie UsfRegistryScriptParser auswerten: gehört das Skript zu diesem Gerät?"""
    offen = getroffen = False       # offen: letzte ?+-Zeile traf nicht, die nächste ?+-Zeile darf es noch
    for z in text.splitlines():
        z = z.split("#")[0].strip()
        if not z:
            continue
        if z[0] not in "?&":
            return not offen
        dazu, werte = z[1] == "+", z[2:]
        if offen and z[:2] != "?+":
            return False
        if z[0] == "&":
            if (mlb in [int(w, 0) for w in werte.split()]) != dazu:
                return False
            continue
        if dazu and getroffen:
            continue
        if ":" in werte:
            wert, maske = (int(w, 0) for w in werte.split(":"))
            trifft = (cdt ^ wert) & maske == 0
        else:
            trifft = cdt in [int(w, 0) for w in werte.split()]
        if dazu:
            getroffen, offen = trifft, not trifft
        elif trifft:
            return False
    return not offen


def ohne_touch(text):
    """/dev/ftm5 und /tbn entfernen, Touch-Gesten aus. Rückgabe (neues Skript, Liste der Änderungen)."""
    aus, geaendert, knoten, weg = [], [], None, False
    for z in text.splitlines():
        roh = z.split("#")[0].strip()
        if roh.startswith("+"):
            knoten = roh[1:]
            weg = any(knoten == p or knoten.startswith(p + "/") for p in ("/dev/ftm5", "/tbn"))
            if weg:
                geaendert.append("ohne " + knoten)
        if weg:
            continue
        m = re.match(r"(single_tap_enable|double_tap_enable|long_press_enable)=(?!0$)", roh)
        if knoten == "/vsc" and m:
            z = m[1] + "=0"
            geaendert.append("/vsc " + z)
        aus.append(z)
    return "\n".join(aus) + "\n", geaendert


def skripte(pfade):
    for p in pfade:
        if os.path.isdir(p):
            yield from skripte(sorted(q for q in (os.path.join(p, n) for n in os.listdir(p)) if os.path.isfile(q)))
        else:
            with open(p, encoding="utf-8", errors="replace") as f:
                yield p, f.read()


# --- Befehle ------------------------------------------------------------------------------------------------------
def vorbereiten(a):
    cdt, mlb = geraetekennung() if a.cdt is None else (a.cdt, a.mlb)
    print("Gerätekennung: CDT 0x%x, MLB %d" % (cdt, mlb))
    aus = []
    for name, text in skripte(a.datei):
        if not passt(text, cdt, mlb):
            print("  – %s: für ein anderes Gerät" % name)
            continue
        geaendert = []
        if not a.mit_touch:
            text, geaendert = ohne_touch(text)
        print("  + %s: %d Byte%s" % (name, len(text.encode()), " (%s)" % "; ".join(geaendert) if geaendert else ""))
        aus.append((name, text))
    return cdt, mlb, aus


def b_laden(k, a):
    if k.geladen() and not a.trotzdem:
        raise UsfFehler("Die Registry gilt schon als geladen (/ loaded ist gesetzt). Android lädt dann nicht noch "
                        "einmal. Der Dienst oriole-aoc-registry muss vor dem AoC-Start aus sein; sonst --trotzdem.")
    cdt, mlb, liste = vorbereiten(a)
    if not liste:
        raise UsfFehler("Kein Skript passt zu diesem Gerät, nichts geladen.")
    for name, text in liste:
        k.reg_skript(text, cdt, mlb)
        print("geladen: " + name)
    if a.fertig:
        k.reg_setzen("/", loaded=1)
        print("/ loaded=1 gesetzt, der AoC legt jetzt die Sensoren an")


def b_reg(k, a, pfad=None, tiefe=0):
    pfad = pfad or a.pfad
    werte, kinder = k.reg_lesen(pfad)
    print("  " * tiefe + pfad)
    for n, w in werte.items():
        print("  " * tiefe + "  %s=%s" % (n, w))
    for kind in kinder:
        b_reg(k, a, pfad.rstrip("/") + "/" + kind, tiefe + 1)


def b_stand(k, a):
    print("Registry geladen: " + ("ja" if k.geladen() else "nein"))
    s = k.sensoren()
    print("Sensoren: %d, davon %d versteckt" % (len(s), sum(x["versteckt"] for x in s)))


def b_sensoren(k, a):
    print("%6s  %-28s %-34s %-12s %10s %10s  %s" % ("Nummer", "Typ", "Name", "Hersteller", "max. Hz", "Bereich", "Pfad"))
    for s in sorted(k.sensoren(), key=lambda s: (s["typ"], s["nr"])):
        hz = "%.1f" % (1e9 / s["min_periode_ns"]) if s["min_periode_ns"] > 0 else "–"
        print("%6d  %-28s %-34s %-12s %10s %10g  %s%s" % (
            s["handle"], "%s (%d.%d)" % (TYPEN.get(s["typ"], "?"), s["typ"], s["nr"]), s["name"], s["hersteller"], hz,
            s["bereich"], s["pfad"] or "", " [versteckt]" if s["versteckt"] else ""))


def meldemodus(typ):
    return EINMALIG if typ in EINMALIG_TYPEN else BEI_AENDERUNG if typ in BEI_AENDERUNG_TYPEN else FORTLAUFEND


def b_messen(k, a):
    liste = k.sensoren()
    treffer = [s for s in liste if str(s["handle"]) == a.sensor or TYPEN.get(s["typ"], "") == a.sensor]
    if not treffer:
        raise UsfFehler("Sensor „%s“ gibt es nicht (siehe: usf.py sensoren)" % a.sensor)
    s = treffer[0]
    modus = meldemodus(s["typ"])
    periode = max(int(1e9 / a.rate), s["min_periode_ns"])
    print("%s (Nummer %d), Modus %d, %g Hz, %g s" % (s["name"], s["handle"], modus, 1e9 / periode, a.zeit))
    abo = k.starten(s["handle"], modus, periode, nicht_wecken=not a.wecken, src=modus == FORTLAUFEND and s["src"])
    n = 0
    try:
        ende = time.monotonic() + a.zeit
        while time.monotonic() < ende:
            k.empfangen(ende - time.monotonic())
            while k.werte:
                _, von, _, liste = k.werte.pop(0)
                for zeit, genau, werte in liste if von == abo else []:
                    n += 1
                    print("%14.6f s  Genauigkeit %d  %s" % (zeit / 1e9, genau, "  ".join("%12.5f" % w for w in werte)))
    except KeyboardInterrupt:
        pass
    finally:
        k.stoppen(s["handle"], abo, nicht_wecken=not a.wecken)
    print("%d Messwerte" % n)


def zahl(s):
    return int(s, 0)


def main(argv=None, kanal=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    u = p.add_subparsers(dest="befehl", required=True)
    for name in ("stand", "fertig", "sensoren"):
        u.add_parser(name)
    u.add_parser("reg").add_argument("pfad", nargs="?", default="/")
    for name in ("laden", "pruefen"):
        q = u.add_parser(name)
        q.add_argument("datei", nargs="+")
        q.add_argument("--cdt", type=zahl, help="Gerätekennung statt aus dem Gerätebaum, z. B. 0x34100")
        q.add_argument("--mlb", type=zahl, default=0)
        q.add_argument("--mit-touch", action="store_true", help="Skript unverändert laden (siehe oben)")
        if name == "laden":
            q.add_argument("--fertig", action="store_true", help="danach / loaded=1 setzen")
            q.add_argument("--trotzdem", action="store_true", help="auch bei schon geladener Registry")
    q = u.add_parser("messen")
    q.add_argument("sensor")
    q.add_argument("--rate", type=float, default=5)
    q.add_argument("--zeit", type=float, default=3)
    q.add_argument("--wecken", action="store_true", help="Weck-Variante (hält das Handy je Nachricht 200 ms wach)")
    a = p.parse_args(argv)
    if a.befehl == "messen" and not a.rate > 0:
        p.error("--rate muss größer als 0 sein")
    try:
        if a.befehl == "pruefen":
            vorbereiten(a)
            return 0
        kanal = kanal or AocKanal()
        try:
            k = Klient(kanal)
            if a.befehl == "fertig":
                k.reg_setzen("/", loaded=1)
            else:
                {"stand": b_stand, "reg": b_reg, "laden": b_laden, "sensoren": b_sensoren,
                 "messen": b_messen}[a.befehl](k, a)
        finally:
            kanal.zu()
    except (UsfFehler, Fehler, OSError) as e:
        print("Fehler: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
