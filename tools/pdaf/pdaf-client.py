#!/usr/bin/env python3
"""Probeclient für den PDAF-Dienst (Protokoll pdaf-protokoll.h, Kamera K.6e).

pdaf-client.py <socket> <dcc.bin> <pd-datei> voll|bin <linse-logisch> [n]
"""
import socket
import struct
import sys

MAGIE = 0x31464450
FMT = '<12I I4f2i3f'           # struct pdaf_anfrage, 88 Byte
assert struct.calcsize(FMT) == 88


def anfrage(art, **f):
    g = dict(pd_breite=0, pd_hoehe=0, pd_sensor_breite=0, pd_sensor_hoehe=0, downsample=0,
             unendlich=0, makro=0, dcc_breite=0, dcc_hoehe=0, dcc_versatz=0, kacheln=0,
             roi=(0.0, 0.0, 0.0, 0.0), fps=0, linse=0, gain=0.0, exp_ns=0.0, bv=0.0)
    g.update(f)
    return struct.pack(FMT, MAGIE, art, g['pd_breite'], g['pd_hoehe'], g['pd_sensor_breite'],
                       g['pd_sensor_hoehe'], g['downsample'], g['unendlich'] & 0xffffffff,
                       g['makro'] & 0xffffffff, g['dcc_breite'], g['dcc_hoehe'], g['dcc_versatz'],
                       g['kacheln'], *g['roi'], g['fps'], g['linse'], g['gain'], g['exp_ns'],
                       g['bv'])


def lies(s, n):
    b = b''
    while len(b) < n:
        t = s.recv(n - len(b))
        if not t:
            raise SystemExit('Verbindung zu')
        b += t
    return b


def main():
    sock, dcc, pdpfad, modus, linse = sys.argv[1:6]
    n = int(sys.argv[6]) if len(sys.argv) > 6 else 4
    binn = modus == 'bin'
    pdw, pdh = (1008, 384) if binn else (2032, 768)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.connect(sock)
    s.sendall(anfrage(0, pd_breite=pdw, pd_hoehe=pdh, pd_sensor_breite=2032, pd_sensor_hoehe=768,
                      downsample=2 if binn else 1, unendlich=416, makro=3443, dcc_breite=8,
                      dcc_hoehe=6, dcc_versatz=1) + open(dcc, 'rb').read())
    magie, rc, k, ms = struct.unpack('<IiIf', lies(s, 16))
    print(f'START rc {rc} {ms:.1f} ms')
    pd = open(pdpfad, 'rb').read()[:pdw * 2 * pdh * 5 // 4]
    for _ in range(3):
        s.sendall(anfrage(1, kacheln=n, roi=(0.25, 0.25, 0.75, 0.75), fps=30, linse=int(linse),
                          gain=8.0, exp_ns=20e6, bv=0.0) + pd)
        magie, rc, k, ms = struct.unpack('<IiIf', lies(s, 16))
        werte = [struct.unpack('<3f', lies(s, 12)) for _ in range(k)]
        print(f'BILD rc {rc} {ms:.1f} ms, Defokus:', ' '.join(f'{d:.0f}/{c:.1f}' for _, c, d in werte))


if __name__ == '__main__':
    main()
