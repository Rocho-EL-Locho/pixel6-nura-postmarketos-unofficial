#!/usr/bin/env python3
"""Zeigt, welche Android-Klassen, -Methoden und -Felder eine App benutzt, die der Android Translation Layer nicht kennt.

  fehlende-funktionen.py api-impl.jar App.apk [weitere Laufzeit-jars …] [--klassen] [--nur TEIL]

api-impl.jar liegt auf dem Handy unter /usr/lib/java/dex/android_translation_layer/. Klassen aus core-oj, core-libart, … (Ordner
…/dex/art) als weitere jars angeben, sonst zählen nur android.*, com.android.* und dalvik.* als prüfbar.
Ein Treffer heißt nicht, dass die App scheitert: Vieles wird nur auf neueren Android-Fassungen oder nie aufgerufen.
"""
import struct
import sys
import zipfile

PRUEFEN = ("Landroid/", "Lcom/android/internal/", "Ldalvik/")
AUSNAHMEN = ("Landroid/support/",)


def uleb(b, o):
    wert = schub = 0
    while True:
        x = b[o]
        o += 1
        wert |= (x & 127) << schub
        schub += 7
        if x < 128:
            return wert, o


class Dex:
    def __init__(self, b):
        self.b = b
        sn, so, tn, to, pn, po, fn, fo, mn, mo, cn, co = struct.unpack_from("<12I", b, 56)
        self.texte = []
        for i in range(sn):
            o = struct.unpack_from("<I", b, so + 4 * i)[0]
            _, o = uleb(b, o)
            self.texte.append(b[o:b.index(0, o)].decode("utf-8", "replace"))
        self.typen = [self.texte[struct.unpack_from("<I", b, to + 4 * i)[0]] for i in range(tn)]
        self.protos = []
        for i in range(pn):
            _, r, p = struct.unpack_from("<III", b, po + 12 * i)
            a = []
            if p:
                n = struct.unpack_from("<I", b, p)[0]
                a = [self.typen[x] for x in struct.unpack_from(f"<{n}H", b, p + 4)]
            self.protos.append("(" + "".join(a) + ")" + self.typen[r])
        self.felder = []
        for i in range(fn):
            c, t, n = struct.unpack_from("<HHI", b, fo + 8 * i)
            self.felder.append((self.typen[c], self.texte[n] + ":" + self.typen[t]))
        self.methoden = []
        for i in range(mn):
            c, p, n = struct.unpack_from("<HHI", b, mo + 8 * i)
            self.methoden.append((self.typen[c], self.texte[n] + self.protos[p]))
        self.klassen = {}
        for i in range(cn):
            c, _, ober, schnitt, _, _, daten, _ = struct.unpack_from("<8I", b, co + 32 * i)
            eltern = [self.typen[ober]] if ober != 0xFFFFFFFF else []
            if schnitt:
                n = struct.unpack_from("<I", b, schnitt)[0]
                eltern += [self.typen[x] for x in struct.unpack_from(f"<{n}H", b, schnitt + 4)]
            eigen = set()
            if daten:
                o = daten
                zahlen = []
                for _ in range(4):
                    w, o = uleb(b, o)
                    zahlen.append(w)
                for art, n in enumerate(zahlen):
                    nr = 0
                    for _ in range(n):
                        d, o = uleb(b, o)
                        nr += d
                        _, o = uleb(b, o)
                        if art < 2:
                            eigen.add(self.felder[nr][1])
                        else:
                            _, o = uleb(b, o)
                            eigen.add(self.methoden[nr][1])
            self.klassen[self.typen[c]] = (eltern, eigen)


def lesen(pfad):
    with zipfile.ZipFile(pfad) as z:
        for n in sorted(z.namelist()):
            if n.startswith("classes") and n.endswith(".dex"):
                yield Dex(z.read(n))


def main():
    arg = [a for a in sys.argv[1:] if not a.startswith("--")]
    nur = None
    if "--nur" in sys.argv:
        nur = sys.argv[sys.argv.index("--nur") + 1]
        arg.remove(nur)
    if len(arg) < 2:
        sys.exit(__doc__)
    bekannt = {}
    for jar in [arg[0]] + arg[2:]:
        for d in lesen(jar):
            bekannt.update(d.klassen)
    app, felder, methoden = {}, set(), set()
    for d in lesen(arg[1]):
        app.update(d.klassen)
        felder.update(d.felder)
        methoden.update(d.methoden)

    def hat(klasse, name, tiefe=0):
        """True, False oder None (Elternklasse unbekannt)"""
        k = bekannt.get(klasse)
        if k is None:
            return None
        if name in k[1]:
            return True
        unklar = False
        for e in k[0]:
            h = hat(e, name, tiefe + 1)
            if h:
                return True
            if h is None and not e.startswith(PRUEFEN) and e != "Ljava/lang/Object;":
                unklar = True
        return None if unklar else False

    fehlt_klasse, fehlt = {}, {}
    for klasse, name in sorted(methoden | felder):
        if not klasse.startswith(PRUEFEN) or klasse.startswith(AUSNAHMEN) or klasse in app:
            continue
        if klasse not in bekannt:
            fehlt_klasse.setdefault(klasse, []).append(name)
        elif hat(klasse, name) is False and not (name.startswith(("getClass()", "hashCode()", "equals(", "toString()", "notify", "wait("))):
            fehlt.setdefault(klasse, []).append(name)
    print(f"{len(fehlt_klasse)} Klassen fehlen ganz, in {len(fehlt)} weiteren fehlen {sum(map(len, fehlt.values()))} Methoden oder Felder")
    for titel, menge in (("Klassen", fehlt_klasse), ("Teile", fehlt)):
        if titel == "Teile" and "--klassen" in sys.argv:
            break
        print(f"== {titel}")
        for k in sorted(menge):
            if nur and nur not in k:
                continue
            print(k[1:-1].replace("/", "."), "" if titel == "Klassen" and "--klassen" in sys.argv else " ".join(menge[k]))


if __name__ == "__main__":
    main()
