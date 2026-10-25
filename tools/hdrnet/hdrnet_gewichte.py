#!/usr/bin/env python3
"""HDRnet-Gewichte (Googles LTM-Netz aus libgoog_catpipe.so, entschleiertes frozen_graph.pb) in ein einfaches
Archiv für libcamera schreiben (Simple-IPA, Algorithmus Ltm). Lokal für das Pixel 6 (Kamera K.5c).

  python3 -I hdrnet_gewichte.py <frozen_graph.pb> <ausgabe.hdrw>

Format (little endian): "HDRW", u32 Version 1, u32 Anzahl; je Tensor: u32 Namenslänge, Name (UTF-8),
u32 Rang, u32 Maße[Rang], float32-Daten zeilenweise wie in TensorFlow (Faltungen [kh, kw, ci, co],
vollverbunden [ein, aus]). Nur float32-Konstanten; die Graphstruktur ist im C++-Code fest (HDRnet).
"""
import os
import struct
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from graphdef import graph  # noqa: E402

ERWARTET = ['splat/conv1', 'splat/conv2', 'splat/conv3', 'splat/conv4', 'local/conv1', 'local/conv2',
            'global/conv1', 'global/conv2', 'global/fc1', 'global/fc2', 'global/fc3', 'prediction/conv1']


def main(ein, aus):
    knoten = graph(open(ein, 'rb').read())
    gewichte = {}
    for k in knoten:
        if k['op'] != 'Const':
            continue
        v = k['attr']['value']['value']
        if isinstance(v, np.ndarray) and v.dtype == np.float32:
            name = k['name'].replace('inference/coefficients/', '')
            gewichte[name] = np.ascontiguousarray(v, dtype='<f4')
    for schicht in ERWARTET:
        if schicht + '/weights' not in gewichte:
            raise SystemExit(f'fehlt: {schicht}/weights')
    with open(aus, 'wb') as f:
        f.write(b'HDRW' + struct.pack('<II', 1, len(gewichte)))
        for name in sorted(gewichte):
            v = gewichte[name]
            n = name.encode()
            f.write(struct.pack('<I', len(n)) + n + struct.pack('<I', v.ndim))
            f.write(struct.pack(f'<{v.ndim}I', *v.shape))
            f.write(v.tobytes())
    gesamt = sum(v.size for v in gewichte.values())
    print(f'{len(gewichte)} Tensoren, {gesamt} Gewichte → {aus}')
    for name in sorted(gewichte):
        print(f'  {name:28} {list(gewichte[name].shape)}')


if __name__ == '__main__':
    main(*sys.argv[1:3])
