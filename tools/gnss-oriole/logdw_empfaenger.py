#!/usr/bin/env python3
# logdw_empfaenger.py – Pixel 6 (postmarketOS, lokal, G.3)
# Ersatz für Androids logd-Schreibsocket: nimmt liblog-Datagramme der Broadcom-
# GNSS-Kette an /dev/socket/logdw an und
#  - verteilt NMEA-Sätze aus gpsd-Meldungen („GL_NMEA[0][$GPGGA,…“) an alle Clients
#    eines Unix-Sockets (GeoClue „nmea-socket“); den lauschenden Socket übergibt
#    systemd (LISTEN_FDS=1, fd 3), sonst wird er selbst angelegt,
#  - beendet sich mit Code 0, wenn --leerlauf Sekunden lang kein Client verbunden ist,
#  - schreibt die letzte Position (GGA mit Fix) höchstens einmal pro Minute,
#  - legt die Bereit-Datei an, sobald lhd „OnLhReady“ meldet,
#  - gibt nur Fehler (E/F) aus, mit GNSS_LOG=voll alles.
# Datagramm (liblog logd_writer): 11 Byte Kopf (id u8, tid u16, sec u32, nsec u32),
# Priorität u8, Tag\0, Text\0; binäre Ereignisse (id 2) werden übersprungen.
import argparse, os, re, socket, struct, sys, threading, time

NMEA_RE = re.compile(r'GL_NMEA\[\d\]\[(\$G[A-Z]{4},[^\]\s]*)')
PRIO = {2: 'V', 3: 'D', 4: 'I', 5: 'W', 6: 'E', 7: 'F'}
SD_LISTEN_FDS_START = 3


def zerlege(d):
    """liblog-Datagramm → (tid, sec, nsec, prio, tag, text) oder None."""
    if len(d) < 13:
        return None
    lid, tid, sec, nsec = struct.unpack_from('<BHII', d, 0)
    if lid == 2:
        return None
    teile = d[12:].split(b'\0')
    tag = teile[0].decode(errors='replace')
    text = teile[1].decode(errors='replace') if len(teile) > 1 else ''
    return tid, sec, nsec, d[11], tag, text


def nmea_aus(tag, text):
    """NMEA-Satz aus einer gpsd-Meldung oder None."""
    if tag != 'gpsd':
        return None
    m = NMEA_RE.search(text)
    return m.group(1) if m else None


def gga_position(satz):
    """GGA mit Fix (Qualität ≥ 1) → (breite, länge) in Grad, sonst None."""
    f = satz.split(',')
    if len(f) < 7 or not f[0].endswith('GGA'):
        return None
    try:
        if int(f[6] or 0) < 1:
            return None
        b = int(f[2][:2]) + float(f[2][2:]) / 60
        l = int(f[4][:3]) + float(f[4][3:]) / 60
    except ValueError:
        return None
    if f[3] == 'S':
        b = -b
    if f[5] == 'W':
        l = -l
    return b, l


class PositionsSpeicher:
    """Letzte Position für den nächsten Start (inject_location)."""

    def __init__(self, pfad, abstand=60.0, uhr=time.monotonic):
        self.pfad, self.abstand, self.uhr = pfad, abstand, uhr
        self.zuletzt = None

    def melde(self, satz):
        """Schreibt die Position aus satz bei Fix und erreichtem Abstand; True = geschrieben."""
        pos = gga_position(satz)
        if pos is None or not self.pfad:
            return False
        jetzt = self.uhr()
        if self.zuletzt is not None and jetzt - self.zuletzt < self.abstand:
            return False
        tmp = self.pfad + '.neu'
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, 'w') as f:
                f.write('%.6f %.6f\n' % pos)
            os.replace(tmp, self.pfad)
        except OSError as fehler:
            print('logdw-empfaenger: Position nicht gespeichert: %s' % fehler, file=sys.stderr, flush=True)
            return False
        self.zuletzt = jetzt
        return True


class Verteiler:
    """Clients am NMEA-Socket; misst, wie lange keiner verbunden ist."""

    def __init__(self, uhr=time.monotonic):
        self.uhr = uhr
        self.clients = []
        self.lock = threading.Lock()
        self.leer_seit = uhr()

    def neu(self, c):
        with self.lock:
            self.clients.append(c)

    def weg(self, c):
        with self.lock:
            if c in self.clients:
                self.clients.remove(c)
                if not self.clients:
                    self.leer_seit = self.uhr()
        try:
            c.close()
        except OSError:
            pass

    def sende(self, satz):
        """An alle Clients, ohne zu blockieren; wer nicht liest, verpasst den Satz."""
        daten = (satz + '\r\n').encode()
        with self.lock:
            liste = self.clients[:]
        for c in liste:
            try:
                c.send(daten, socket.MSG_DONTWAIT)
            except BlockingIOError:
                pass
            except OSError:
                self.weg(c)

    def leerlauf(self):
        """Sekunden ohne Client (0, solange einer verbunden ist)."""
        with self.lock:
            return 0.0 if self.clients else self.uhr() - self.leer_seit


def beobachte(v, c):
    """Trennung erkennen: GeoClue schickt nichts, recv liefert erst beim Schließen b''."""
    try:
        while c.recv(256):
            pass
    except OSError:
        pass
    v.weg(c)


def annehmen(v, srv):
    while True:
        c, _ = srv.accept()
        v.neu(c)
        threading.Thread(target=beobachte, args=(v, c), daemon=True).start()


def lausch_socket(pfad):
    """Lauschender NMEA-Socket: von systemd (fd 3) oder selbst angelegt."""
    if os.environ.pop('LISTEN_FDS', None) == '1':
        os.environ.pop('LISTEN_PID', None)
        return socket.socket(fileno=SD_LISTEN_FDS_START)
    try:
        os.unlink(pfad)
    except FileNotFoundError:
        pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(pfad)
    os.chmod(pfad, 0o666)
    s.listen(4)
    return s


def logdw_socket(pfad):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    try:
        os.unlink(pfad)
    except FileNotFoundError:
        pass
    s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
    s.bind(pfad)
    os.chmod(pfad, 0o600)   # nur die Kette (root) schreibt; sonst ließe sich NMEA fälschen
    s.settimeout(1.0)
    return s


def verarbeite(datagramm, v, speicher, bereit, voll, aus=sys.stdout):
    z = zerlege(datagramm)
    if z is None:
        return
    tid, sec, nsec, prio, tag, text = z
    satz = nmea_aus(tag, text)
    if satz:
        v.sende(satz)
        speicher.melde(satz)
    if bereit and tag == 'lhd' and 'OnLhReady' in text and not os.path.exists(bereit):
        open(bereit, 'w').close()
    if voll or prio >= 6:
        zeit = time.strftime('%H:%M:%S', time.localtime(sec))
        for t in text.rstrip('\n').split('\n'):
            print(f'{zeit}.{nsec // 1000000:03d} {tid:5d} {PRIO.get(prio, prio)} {tag}: {t}', file=aus, flush=True)


def main(argv=None):
    a = argparse.ArgumentParser(description='logd-Ersatz und NMEA-Verteiler für die Broadcom-GNSS-Kette')
    a.add_argument('logdw')
    a.add_argument('nmea')
    a.add_argument('--position')
    a.add_argument('--bereit')
    a.add_argument('--leerlauf', type=float, default=60.0)
    o = a.parse_args(argv)
    voll = os.environ.get('GNSS_LOG') == 'voll'
    v = Verteiler()
    speicher = PositionsSpeicher(o.position)
    srv = lausch_socket(o.nmea)
    threading.Thread(target=annehmen, args=(v, srv), daemon=True).start()
    s = logdw_socket(o.logdw)
    while v.leerlauf() < o.leerlauf:
        try:
            d = s.recv(65536)
        except socket.timeout:
            continue
        verarbeite(d, v, speicher, o.bereit, voll)
    return 0


if __name__ == '__main__':
    sys.exit(main())
