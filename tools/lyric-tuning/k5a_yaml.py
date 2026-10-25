#!/usr/bin/env python3
"""K.5a: libcamera-Tuning-Datei (Simple-IPA, Software-ISP) für die Frontkamera aus Androids Abstimmung erzeugen.

  python3 -I k5a_yaml.py <medusa_snapshot_cc.txt> <medusa_snapshot_basic.txt> <lsc.json> <imx355.yaml> [look.json]

- Awb (bayes): Androids Graupunkte (reference_point_list) als colourGains (1/(R/G), 1/(B/G)).
- Ccm: Satz „natural“ (ohne Gesichter) bei mittlerer Helligkeit (BV 940..1150). Androids Farbtemperatur-Bereiche
  überlappen; im Überlappungsbereich wird überblendet, sonst gilt die Matrix des Bereichs. Das wird mit je zwei
  Stützstellen pro Matrix nachgebildet (libcamera interpoliert linear).
- Lsc: die vier Tabellen der hellen BV-Stufe, G = Mittel aus Gr und Gb; Bereiche wie bei der Ccm als Plateaus.
- Look (mit look.json aus k5b_look.py): Androids RGB-Tonkurve (65 Punkte) und die 17³-Farbtabelle (CLUT) der
  normalen BV-Stufe (−3,05…0,81; für beide CCT-Bereiche gleich). Die Dunkelstufe ist neutral → gainFade.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pbtext  # noqa: E402

CCM_BV = (940, 1150)
CLUT_BEREICH = 'BV -3.05..0.81 / CCT 1..4800'


def eins(knoten, name, vorgabe=None):
    w = knoten.get(name)
    return w[0] if w else vorgabe


def plateaus(bereiche):
    """[(von, bis, wert)] mit überlappenden/getrennten Bereichen → sortierte Stützstellen [(ct, wert)].

    Jeder Wert gilt in seinem Bereich ohne die Überlappungen mit den Nachbarn; zwischen den Plateaus wird
    linear übergeblendet (wie Android in Überlappungen bzw. Lücken)."""
    bereiche = sorted(bereiche, key=lambda b: b[0])
    stuetz = []
    letzter = len(bereiche) - 1
    for i, (von, bis, wert) in enumerate(bereiche):
        # Am Rand genügt eine Stützstelle, libcamera hält den Wert außerhalb fest.
        a = max(von, bereiche[i - 1][1]) if i > 0 else None
        b = min(bis, bereiche[i + 1][0]) if i < letzter else None
        a = b if a is None else a
        b = a if b is None else b
        if a > b:  # Bereich vollständig überdeckt: Mitte nehmen
            a = b = (von + bis) // 2
        stuetz.append((a, wert))
        if b != a:
            stuetz.append((b, wert))
    cts = [c for c, _ in stuetz]
    assert cts == sorted(cts) and len(set(cts)) == len(cts), cts
    return stuetz


def ccm_stuetzen(cc):
    tab = eins(cc, 'ccm_tuning_table')
    natural = eins(eins(tab, 'ccm_set'), 'ccm_selection_set_natural')
    for bvl in natural.get('ccm_selection_bv_list', []):
        bv = eins(bvl, 'bv_value')
        if (eins(bv, 'bv_down'), eins(bv, 'bv_up')) == CCM_BV:
            bereiche = []
            for reg in bvl.get('region_list', []):
                c = eins(reg, 'cct_value')
                bereiche.append((eins(c, 'cct_down'), eins(c, 'cct_up'), eins(eins(reg, 'ccm_value'), 'ccm')))
            return plateaus(bereiche)
    raise SystemExit(f'BV {CCM_BV} nicht gefunden')


def graupunkte(b):
    pts = []
    for p in eins(b, 'reference_point_list').get('reference_point_list', []):
        pts.append((eins(p, 'cct'), 1.0 / eins(p, 'rg'), 1.0 / eins(p, 'bg')))
    return sorted(pts)


def lsc_stuetzen(tabellen):
    hell = [t for t in tabellen if t['oben'][1] > 0]
    bereiche = []
    for t in hell:
        g = [(a + b) / 2 for a, b in zip(t['gr'], t['gb'])]
        bereiche.append((max(t['unten'][0], 1), t['unten'][1], (t['r'], g, t['b'])))
    return hell[0]['breite'], hell[0]['hoehe'], plateaus(bereiche)


def zahlen(werte, je_zeile, einzug, fmt='{:.4f}'):
    zeilen = []
    for i in range(0, len(werte), je_zeile):
        zeilen.append(einzug + ', '.join(fmt.format(w) for w in werte[i:i + je_zeile]))
    return ',\n'.join(zeilen)


def look_abschnitt(look):
    o = ['  - Look:', '      # Android RGB tone curve and colour lookup table (CLUT, ' + CLUT_BEREICH + ')']
    gx = look['gamma']['static']['gamma_x'][0]
    gy = look['gamma']['dynamic'][0]['param']['gamma_r'][0]
    o.append('      toneCurve:')
    o.append('        x: [')
    o.append(zahlen(gx, 13, '            ', '{:.6f}'))
    o.append('          ]')
    o.append('        y: [')
    o.append(zahlen(gy, 13, '            ', '{:.6f}'))
    o.append('          ]')
    tab = [e for e in look['clut']['dynamic'] if e['bereich'] == CLUT_BEREICH][0]['param']
    o.append('      clut:')
    o.append('        size: 17')
    # je R-Index eine Liste mit 17×17 Werten (libcamera-YAML erlaubt höchstens 1000 Einträge pro Liste)
    for name in ('u', 'v'):
        werte = tab[f'lut_{name}'][0]
        o.append(f'        {name}:')
        for r in range(17):
            o.append('          - [')
            o.append(zahlen(werte[r * 289:(r + 1) * 289], 17, '              ', '{:.4f}'))
            o.append('            ]')
    o.append('      gainFadeStart: 8.0')
    o.append('      gainFadeEnd: 24.0')
    return o


def main(cc_pfad, basis_pfad, lsc_pfad, ausgabe, look_pfad=None):
    cc = pbtext.lies(cc_pfad)
    basis = pbtext.lies(basis_pfad)
    with open(lsc_pfad) as f:
        lsc = json.load(f)

    o = []
    o.append('# SPDX-License-Identifier: CC0-1.0')
    o.append('%YAML 1.1')
    o.append('---')
    o.append('# Pixel 6 (google-oriole) front camera IMX355. Values derived from the Android camera tuning of the')
    o.append('# device (Pixel 6 port, K.5a: tools/lyric-tuning/k5a_yaml.py). Local, not for upstream.')
    o.append('version: 1')
    o.append('algorithms:')
    o.append('  - BlackLevel:')
    o.append('      blackLevel: 4096')
    o.append('  - Awb:')
    o.append('      algorithm: bayes')
    o.append(f'      initialColourTemperature: {eins(basis, "initial_cct")}')
    o.append('      colourGains:')
    for ct, gr, gb in graupunkte(basis):
        o.append(f'        - ct: {ct}')
        o.append(f'          gains: [ {gr:.4f}, {gb:.4f} ]')
    o.append('      AwbMode:')
    o.append('        AwbAuto:')
    o.append('          lo: 2000')
    o.append('          hi: 7500')
    o.append('      priors:')
    o.append('        - lux: 0')
    o.append('          ct: [ 2000, 7500 ]')
    o.append('          probability: [ 1.0, 1.0 ]')
    o.append('      transversePos: 0.02')
    o.append('      transverseNeg: 0.02')
    o.append('  - Ccm:')
    o.append(f'      # Android "natural" set at BV {CCM_BV[0]}..{CCM_BV[1]}')
    o.append('      ccms:')
    for ct, m in ccm_stuetzen(cc):
        o.append(f'        - ct: {ct}')
        o.append('          ccm: [ ' + ',\n                 '.join(
            ', '.join(f'{x:8.4f}' for x in m[r * 3:r * 3 + 3]) for r in range(3)) + ' ]')
    breite, hoehe, stuetzen = lsc_stuetzen(lsc)
    o.append('  - Lsc:')
    o.append('      # gains over the full pixel array, outer nodes on its edges')
    o.append(f'      grid: [ {breite}, {hoehe} ]')
    # K.5d: nur der Helligkeitsanteil wird ausgeblendet (Farbe bleibt), dank Entrauschen erst ab Verstärkung 16
    o.append('      gainFadeStart: 16.0')
    o.append('      gainFadeEnd: 64.0')
    o.append('      sets:')
    for ct, (r, g, b) in stuetzen:
        o.append(f'        - ct: {ct}')
        for name, werte in (('r', r), ('g', g), ('b', b)):
            o.append(f'          {name}: [')
            o.append(zahlen(werte, breite, '              ', '{:.3f}'))
            o.append('            ]')
    if look_pfad:
        with open(look_pfad) as f:
            o += look_abschnitt(json.load(f))
    o.append('  - Adjust:')
    # K.5c: Googles Belichtung (gcam AE über den Dienst gcam-google-oriole); ohne Dienst die Agc aus K.5b
    # (eigene Werte: Lichter schützen, im Dunkeln bis 15 fps wie Androids Front-Sucher „15fps_viewfinder“)
    o.append('  - GcamAe:')
    o.append('      socket: /run/gcam-ae.sock')
    o.append('      maxExposureTime: 66667')
    # K.5d: im Dunkeln erst länger belichten (bis 15 fps wie Androids Front-Sucher), dann verstärken
    o.append('      lowLightGain: 4.0')
    o.append('      fallback:')
    o.append('        highlightQuantile: 0.02')
    o.append('        highlightTarget: 0.9')
    o.append('        highlightMinMsv: 1.5')
    o.append('        maxFrameDuration: 66667')
    o.append('        longFrameGain: 4.0')
    # K.5c: lokale Tonwertanpassung mit Googles HDRnet (Gewichte im Paket gcam-google-oriole)
    o.append('  - Ltm:')
    o.append('      model: /usr/lib/gcam-oriole/hdrnet0.hdrw')
    o.append('      gridFilter: 0.75')
    # K.5d: Entrauschen vor dem Debayer; Rauschmodell aus RAW-Paaren gemessen (2026-10-25, Verstärkung 1–16,
    # Androids HQDNS-Tabelle ist dasselbe Modell × ~0,55), Stärke nach Sichtprüfung, R/B wie Androids std_factor
    o.append('  - Denoise:')
    o.append('      noiseModel: [ 1.89e-4, 6.4e-8, 4.0e-7 ]')
    o.append('      strength:')
    o.append('        gain: [ 1.0, 4.0, 16.0, 64.0 ]')
    o.append('        value: [ 1.0, 1.25, 2.0, 2.5 ]')
    o.append('      rbFactor: 1.4')
    # K.5d Stufe 1b: Farbrauschen auf halber Auflösung, Schwellen 2σ (Helligkeit) / 3σ (Farbe)
    o.append('      chroma:')
    o.append('        gain: [ 1.0, 64.0 ]')
    o.append('        value: [ 1.0, 1.0 ]')
    o.append('        guide: 2.0')
    o.append('        range: 3.0')
    # K.5d Stufe 2: zeitlich, Mindestgewicht des aktuellen Bildes (Android min_curr_weights 0,4), Bewegung 2–5σ
    o.append('      temporal:')
    o.append('        gain: [ 1.0, 8.0, 64.0 ]')
    o.append('        value: [ 0.5, 0.35, 0.3 ]')
    o.append('        scale: 0.25')
    o.append('        motion: [ 2.0, 5.0 ]')
    # K.5d: Schärfen (Unscharfmaske mit Kernschwelle, Androids nsmix/sharp sinngemäß)
    o.append('      sharpen:')
    o.append('        gain: [ 1.0, 16.0, 64.0 ]')
    o.append('        value: [ 0.8, 0.5, 0.25 ]')
    o.append('        coring: [ 0.004, 0.008, 0.012 ]')
    o.append('        halo: 0.02')
    # K.5d: Anteil der Querfarb-Feinstruktur im Demosaik = Androids dmsc hpf_power je Verstärkung
    o.append('      demosaic:')
    o.append('        gain: [ 1.0, 4.0, 32.0, 64.0, 128.0 ]')
    o.append('        value: [ 0.5, 0.4, 0.4, 0.2, 0.08 ]')
    o.append('...')
    with open(ausgabe, 'w') as f:
        f.write('\n'.join(o) + '\n')
    print('CCM-Stützstellen:', [ct for ct, _ in ccm_stuetzen(cc)])
    print('LSC-Stützstellen:', [ct for ct, _ in stuetzen])
    print('→', ausgabe)


if __name__ == '__main__':
    main(*sys.argv[1:6])
