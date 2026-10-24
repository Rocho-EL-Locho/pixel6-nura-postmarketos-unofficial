#!/usr/bin/env python3
"""Testclient für den gcam-AE-Dienst (Protokoll gcam-ae-protokoll.h): graue Szene in mehreren Helligkeiten.

  python3 -I gcam-ae-client.py <socket-pfad>
"""
import socket
import struct
import sys

MAGIE = 0x31454147
H, V = 64, 48
Z = H * V
ANFRAGE = struct.Struct('<IIIIiIqii4f5f4f9f3fI')
ANTWORT = struct.Struct('<Ii9fi3f')
assert ANFRAGE.size == 144 and ANTWORT.size == 60


def anfrage(sock, grau, belichtung_ms=10.0, gain=1.0):
    kopf = ANFRAGE.pack(MAGIE, 0, H, V, 959, 0, 0,
                        1, 5,                                # sensor_id, ux_mode (Dritt-App)
                        16.0, -1.0, 100.0, 2.0,              # SensorInfo
                        belichtung_ms * gain, 24.0, -1.0, belichtung_ms, gain,
                        2.0, 1.0, 1.0, 1.6,                  # WB RGGB
                        1, 0, 0, 0, 1, 0, 0, 0, 1,           # CCM
                        0.013, 66.7, 0.0, 0)
    pixel = 171
    faktor = (0.5, 1.0, 1.0, 0.625)                          # R, Gr, Gb, B
    summen = b''.join(struct.pack(f'<{Z}I', *([int(grau * f * pixel)] * Z)) for f in faktor)
    zahlen = b''.join(struct.pack(f'<{Z}H', *([pixel] * Z)) for _ in faktor)
    leer32 = bytes(4 * 4 * Z)
    leer16 = bytes(4 * 2 * Z)
    sock.sendall(kopf + summen + zahlen + leer32 + leer16)
    daten = b''
    while len(daten) < ANTWORT.size:
        teil = sock.recv(ANTWORT.size - len(daten))
        if not teil:
            raise SystemExit('Dienst hat die Verbindung geschlossen')
        daten += teil
    return ANTWORT.unpack(daten)


def main(pfad):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(pfad)
    print(f'{"Grau":>6} {"rc":>3} {"f_short":>8} {"f_long":>8} {"Helligk":>8} {"rcF":>4} '
          f'{"Zeit_ms":>8} {"Gain":>6} {"Dauer":>6}')
    for grau in (2, 10, 40, 120, 300, 600, 900):
        w = anfrage(s, grau)
        (_, rc, fs, fl, _fp, _is, _il, _ip, hell, _ls, _su, rcf, zeit, gain, dauer) = w
        print(f'{grau:6} {rc:3} {fs:8.2f} {fl:8.2f} {hell:8.2f} {rcf:4} {zeit:8.2f} {gain:6.2f} {dauer:6.2f}')
    s.close()


if __name__ == '__main__':
    main(sys.argv[1])
