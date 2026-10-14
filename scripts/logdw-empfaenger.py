#!/usr/bin/env python3
# Ersatz für Androids logd-Schreibsocket (Pixel 6, lokal): nimmt liblog-Datagramme
# an /dev/socket/logdw an und schreibt sie lesbar nach stdout.
# Format (liblog logd_writer): 11 Byte Kopf (id u8, tid u16, sec u32, nsec u32),
# dann Priorität u8, Tag\0, Text\0 (nur Text-Logs; binäre Ereignisse werden übersprungen).
# Optional zweites Argument: Unix-Socket, an dem NMEA-Sätze aus gpsd-Meldungen
# („GL_NMEA[0][$GPGGA,…“) für GeoClue (nmea-socket) bereitgestellt werden.
import os, re, socket, struct, sys, threading, time
PFAD = sys.argv[1] if len(sys.argv) > 1 else '/dev/socket/logdw'
NMEA_SOCK = sys.argv[2] if len(sys.argv) > 2 else None
NMEA_RE = re.compile(r'GL_NMEA\[\d\]\[(\$G[A-Z]{4},[^\]\s]*)')
clients, lock = [], threading.Lock()

def nmea_server(pfad):
    try:
        os.unlink(pfad)
    except FileNotFoundError:
        pass
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(pfad)
    os.chmod(pfad, 0o666)
    srv.listen(4)
    while True:
        c, _ = srv.accept()
        with lock:
            clients.append(c)

def nmea_send(satz):
    daten = (satz + '\r\n').encode()
    with lock:
        for c in clients[:]:
            try:
                c.sendall(daten)
            except OSError:
                clients.remove(c)

if NMEA_SOCK:
    threading.Thread(target=nmea_server, args=(NMEA_SOCK,), daemon=True).start()
PRIO = {2: 'V', 3: 'D', 4: 'I', 5: 'W', 6: 'E', 7: 'F'}
os.makedirs(os.path.dirname(PFAD), exist_ok=True)
try:
    os.unlink(PFAD)
except FileNotFoundError:
    pass
s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
s.bind(PFAD)
os.chmod(PFAD, 0o666)
while True:
    d = s.recv(65536)
    if len(d) < 13:
        continue
    lid, tid, sec, nsec = struct.unpack_from('<BHII', d, 0)
    if lid == 2:   # LOG_ID_EVENTS (binär)
        continue
    prio = d[11]
    teile = d[12:].split(b'\0')
    tag = teile[0].decode(errors='replace')
    msg = teile[1].decode(errors='replace') if len(teile) > 1 else ''
    zeit = time.strftime('%H:%M:%S', time.localtime(sec))
    if NMEA_SOCK and tag == 'gpsd':
        m = NMEA_RE.search(msg)
        if m:
            nmea_send(m.group(1))
    for zeile in msg.rstrip('\n').split('\n'):
        print(f'{zeit}.{nsec // 1000000:03d} {tid:5d} {PRIO.get(prio, prio)} {tag}: {zeile}', flush=True)
