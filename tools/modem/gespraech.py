#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Ton im Gespräch: Wege im AoC schalten und die Sprachkanäle offen halten (Pixel 6, als root).

  gespraech.py dienst                                 Gespräche von ModemManager verfolgen (oriole-gespraech.service)
  gespraech.py probe [hoerer|lautsprecher] SEKUNDEN   von Hand einschalten

Der Ton läuft nicht über Linux: Modem ↔ AoC ↔ Verstärker und Mikrofone. Offen ist der Weg aber nur, solange die Kanäle EP5
(Wiedergabe, Gerät 4) und EP4 (Aufnahme, Gerät 11) vorbereitet und gestartet sind; Daten fließen dort keine. Das macht unter
Android der Audio-HAL, hier diese Datei (Vorbild: aoc-voiced von TheNoswad, GPL-3.0-or-later). Schalterstellungen aus Androids
mixer_paths.xml: voice-callP/C, voice-handset(-mic), voice-speaker(-mic). Das Sprachmodul im AoC (Aufbereitung, Lautstärke) lädt
„Audio DSP Mode = Telephony“; Abstimmung und Lautstärkestufe schickt voice_tuning.py aus oriole-audio.

Lautstärketasten: im Gespräch abgefangen, sieben Stufen wie unter Android, je Ausgang gemerkt. Die Musiklautstärke bleibt, wie sie ist.

Bluetooth: Ist ein Headset verbunden (oriole-headset), wandert der Ton dorthin, sobald dessen Sprachverbindung steht, sonst bleibt er
am Handy. Modem ↔ AoC ↔ Bluetooth-Chip, wieder ohne Linux. Die Lautstärke regelt dann das Headset, das Sprachmodul steht auf
höchster Stufe (AudioPolicyManager). Schaltfolge aus audio_bt_aoc.so (refine_setting, apply_setting, update_bt_mode), REA 2026-12-17.
"""
import ctypes
import json
import os
import signal
import subprocess
import sys
import time

sys.path.append("/usr/lib/oriole-audio")
try:
    import voice_tuning as sprache
except ImportError:     # ohne oriole-audio: Gespräche wie früher, unbearbeitet und ohne Lautstärkestufen
    sprache = None

KARTE = "0"
WIEDERGABE, AUFNAHME = 4, 11
# während des Gesprächs, unabhängig vom Ausgang
GESPRAECH = {"Audio DSP Mode": "Telephony", "AoC Modem Downlink ASRC Mode": "ASP_ON", "Voice Call Mic Source": "Builtin_MIC", "MIC DC Blocker": "1",
             "BUILDIN MIC ID CAPTURE LIST": "0,1,2,-1", "MIC HW Gain At High Power Mode (cB)": "130", "Incall Sink Mute": "0",
             "Incall Mic Mute": "0", "Voice Call Mic Mute": "0", "Voice Call Audio Enable": "1", "TDM_0_RX Mixer EP5": "1",
             "EP4 TX Mixer INTERNAL_MIC_TX": "1"}
# Hörer wie voice-handset: oben an ASP (am Lautsprecher-DSP vorbei) mit Verstärkung 6 statt 17, unten stumm. Die Verstärkung
# steht zuerst, damit es am Ohr nie laut wird. Lautsprecher wie voice-speaker: nur unten; Sprache liegt einkanalig in Slot 0.
# Die Stromgrenze des Boost-Wandlers (ab Kernel r316) ist bei Android im Gespräch 3,5 A; unbekannte Regler übergeht mixer().
WEGE = {"hoerer": {"L Analog PCM Volume": "6", "L PCM Source": "ASP", "L DSP RX1 Source": "ASPRX1", "L DSP RX2 Source": "ASPRX1",
                   "R DSP RX1 Source": "Zero", "R DSP RX2 Source": "Zero", "L Boost Peak Current Limit": "3.50A"},
        "lautsprecher": {"L DSP RX1 Source": "Zero", "L DSP RX2 Source": "Zero", "L PCM Source": "DSP",
                         "R DSP RX1 Source": "ASPRX1", "R DSP RX2 Source": "ASPRX2", "R Boost Peak Current Limit": "3.50A"}}
# Anschluss der Sprachkanäle: am Handy oder am Bluetooth-Chip (mixer_paths.xml: voice-callP bt, voice-callC bt-mic, bt-mic)
AM_HANDY = {"BT_RX Mixer EP5": "0", "EP4 TX Mixer BT_TX": "0", "BT Mode": "Unconfigured", "TDM_0_RX Mixer EP5": "1",
            "EP4 TX Mixer INTERNAL_MIC_TX": "1", "Voice Call Mic Source": "Builtin_MIC", "Audio Capture Mic Source": "Builtin_MIC"}
AM_HEADSET = {"TDM_0_RX Mixer EP5": "0", "EP4 TX Mixer INTERNAL_MIC_TX": "0", "BT_RX Format": "S16_LE", "BT_TX Format": "S16_LE",
              "BT_RX Chan": "One", "BT_TX Chan": "One", "Voice Call Mic Source": "BT_MIC", "Audio Capture Mic Source": "BT_MIC",
              "BT_RX Mixer EP5": "1", "EP4 TX Mixer BT_TX": "1"}
FUNKART = {8000: ("SR_8K", "SCO"), 16000: ("SR_16K", "ESCO"), 32000: ("SR_32K", "ESCO_SWB")}
VORHER = "/run/oriole-gespraech/vorher.json"     # Mixerstand vor dem Gespräch, falls der Dienst mittendrin endet
STUFEN_DATEI = "/var/lib/oriole-gespraech/stufen.json"
STUFE_VORGABE = 4        # 0…6; Android: 5 von 7 (AudioService: drei Viertel von ro.config.vc_call_vol_steps)
LEISER, LAUTER, EINSCHALTTASTE = 114, 115, 116
HALTEN_AB, HALTEN_TAKT = 400, 150       # ms, gedrückte Taste wiederholt
NACH_AUFBAU = 160        # ms zwischen Sprachverbindung und Umschalten (adev_set_parameters, BT_SCO=on)
MM = "org.freedesktop.ModemManager1"
HEADSET, HPFAD = "org.oriole.Headset", "/org/oriole/Headset"
NAME, PFAD = "org.oriole.Gespraech", "/org/oriole/Gespraech"
XML = """<node><interface name="org.oriole.Gespraech">
  <method name="Lautsprecher"><arg type="b" direction="in"/></method>
  <method name="Stumm"><arg type="b" direction="in"/></method>
  <method name="Stand"><arg type="b" direction="out"/><arg type="b" direction="out"/><arg type="b" direction="out"/></method>
  <method name="Ausgang"><arg type="s" direction="out"/></method>
  <signal name="Ausgang"><arg type="s" name="weg"/></signal>
  <signal name="Geaendert"><arg type="b" name="gespraech"/><arg type="b" name="lautsprecher"/><arg type="b" name="stumm"/></signal>
  <signal name="Lautstaerke"><arg type="u" name="stufe"/><arg type="u" name="hoechste"/></signal>
  <signal name="KlingelnStumm"/>
</interface></node>"""
A = None


def mixer(name, wert=None):
    """setzen oder lesen; → Wert vorher (Aufzählungen als Zahl)"""
    r = subprocess.run(["amixer", "-c", KARTE, "cget", "name=" + name], capture_output=True, text=True)
    alt = next((z.split("values=")[1] for z in r.stdout.splitlines() if ": values=" in z), None)
    if wert is not None and alt is not None:
        w = subprocess.run(["amixer", "-q", "-c", KARTE, "cset", "name=" + name, str(wert)], capture_output=True, text=True)
        if w.returncode:
            print("Mixer %s = %s: %s" % (name, wert, w.stderr.strip()[:80]), flush=True)
    return alt


def alsa():
    global A
    if not A:
        A = ctypes.CDLL("libasound.so.2")
        A.snd_strerror.restype = ctypes.c_char_p
        for f in ("boundary",):
            getattr(A, "snd_pcm_sw_params_get_" + f).argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        A.snd_pcm_sw_params_set_stop_threshold.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
    return A


class Kanal:
    """hostless-PCM: öffnen, vorbereiten, starten, sonst nichts"""

    def __init__(self, geraet, aufnahme):
        a, self.p = alsa(), ctypes.c_void_p()
        self.ok(a.snd_pcm_open(ctypes.byref(self.p), b"hw:%s,%d" % (KARTE.encode(), geraet), int(aufnahme), 0), "öffnen")
        try:
            # S16_LE, verschachtelt, 48 kHz, 80 ms
            self.ok(a.snd_pcm_set_params(self.p, 2, 3, 1 if aufnahme else 2, 48000, 0, 80000), "einstellen")
            sw = ctypes.c_void_p()
            a.snd_pcm_sw_params_malloc(ctypes.byref(sw))
            a.snd_pcm_sw_params_current(self.p, sw)
            g = ctypes.c_ulong()
            a.snd_pcm_sw_params_get_boundary(sw, ctypes.byref(g))
            a.snd_pcm_sw_params_set_stop_threshold(self.p, sw, g)   # nie wegen fehlender Daten anhalten
            self.ok(a.snd_pcm_sw_params(self.p, sw), "Schwelle")
            a.snd_pcm_sw_params_free(sw)
            self.ok(a.snd_pcm_prepare(self.p), "vorbereiten")
            self.ok(a.snd_pcm_start(self.p), "starten")
        except OSError:
            self.zu()
            raise

    def ok(self, e, was):
        if e < 0:
            raise OSError(-e, "%s: %s" % (was, A.snd_strerror(e).decode()))

    def zu(self):
        if self.p:
            A.snd_pcm_drop(self.p)
            A.snd_pcm_close(self.p)
            self.p = None


class Gespraech:
    def __init__(self):
        self.vorher, self.kanaele, self.weg = {}, [], "hoerer"
        self.funk = None            # am Headset: (Abtastrate, Geräuschunterdrückung am Telefon)
        self.rate, self.modul = 16000, sprache and sprache.VoiceModule()
        self.stufen = {"hoerer": STUFE_VORGABE, "lautsprecher": STUFE_VORGABE}
        try:
            with open(STUFEN_DATEI) as f:
                self.stufen.update({k: int(w) for k, w in json.load(f).items() if k in self.stufen and 0 <= int(w) <= 6})
        except (OSError, ValueError, AttributeError):
            pass

    def setzen(self, werte):
        for n, w in werte.items():
            alt = mixer(n, w)
            self.vorher.setdefault(n, alt)
        if os.path.isdir(os.path.dirname(VORHER)):
            with open(VORHER, "w") as f:
                json.dump(self.vorher, f)

    def an(self, weg="hoerer"):
        if self.kanaele:
            self.umschalten(weg)
            return
        self.setzen(GESPRAECH)
        self.weg, self.funk = weg, None
        self.setzen(WEGE[weg])
        try:
            self.oeffnen()
        except OSError:
            self.aus()
            raise
        self.abstimmen()

    def oeffnen(self):
        for k in self.kanaele:
            k.zu()
        self.kanaele = []
        self.kanaele.append(Kanal(WIEDERGABE, False))
        self.kanaele.append(Kanal(AUFNAHME, True))

    def umschalten(self, weg, funk=None):
        """weg: hoerer, lautsprecher oder bluetooth, dann mit funk = (Abtastrate, Geräuschunterdrückung am Telefon)"""
        neu = (weg == "bluetooth" or self.weg == "bluetooth") and (weg, funk) != (self.weg, self.funk) or not self.kanaele
        if neu:             # andere Gegenstelle im AoC: Kanäle schließen, umstecken, wieder öffnen
            for k in self.kanaele:
                k.zu()
            self.kanaele = []
            if weg == "bluetooth":
                rate, art = FUNKART[funk[0]]
                self.setzen({"BT_RX Sample Rate": rate, "BT_TX Sample Rate": rate, "BT Mode": art, **AM_HEADSET})
            else:
                self.setzen(AM_HANDY)
        self.setzen(WEGE.get(weg, {}))
        self.weg, self.funk = weg, funk
        if neu:
            self.oeffnen()
        self.abstimmen()

    def geraet(self):
        if self.weg == "bluetooth":
            return sprache.BLUETOOTH_NREC if self.funk[1] else sprache.BLUETOOTH
        return sprache.SPEAKER if self.weg == "lautsprecher" else sprache.EARPIECE

    def abstimmen(self):
        """Androids Sprachabstimmung für Ausgang und Bandbreite; solange bleibt der Ton aus"""
        if not self.modul or not self.kanaele:
            return
        mixer("Incall Sink Mute", 1)
        try:
            for versuch in range(10):       # das Sprachmodul braucht nach „Telephony“ einen Augenblick
                try:
                    stufe = self.stufen.get(self.weg, 6)        # Bluetooth: voll, das Headset regelt
                    self.modul.configure(self.geraet(), self.rate, stufe)
                    print("Sprachabstimmung %s, %d Hz, Stufe %d" % (self.weg, self.rate, stufe + 1), flush=True)
                    break
                except OSError as e:
                    if versuch == 9:
                        print("Sprachabstimmung:", e, flush=True)
                    time.sleep(0.05)
        finally:
            mixer("Incall Sink Mute", 0)

    def bandbreite(self, rate):
        if rate != self.rate and rate in (8000, 16000, 32000, 48000):
            self.rate = rate
            self.abstimmen()

    def lauter(self, um):
        """eine Stufe lauter oder leiser; → Stufe 0…6"""
        n = min(max(self.stufen[self.weg] + um, 0), 6)
        if n != self.stufen[self.weg] and self.modul:
            try:
                self.modul.set_level(n)
            except OSError as e:
                print("Lautstärke:", e, flush=True)
                return self.stufen[self.weg]
            self.stufen[self.weg] = n
        return n

    def merken(self):
        try:
            with open(STUFEN_DATEI + ".neu", "w") as f:
                json.dump(self.stufen, f)
            os.replace(STUFEN_DATEI + ".neu", STUFEN_DATEI)
        except OSError:
            pass

    def stumm(self, ja):
        mixer("Voice Call Mic Mute", int(ja))

    def aus(self):
        for k in self.kanaele:
            k.zu()
        self.kanaele = []
        for n, w in reversed(list(self.vorher.items())):
            if w is not None:
                mixer(n, w)
        self.vorher, self.weg, self.funk = {}, "hoerer", None
        if os.path.exists(VORHER):
            os.unlink(VORHER)


class Tasten:
    """Lautstärketasten im Gespräch abfangen. Am selben Gerät hängt die Einschalttaste; sie geht über uinput unverändert weiter."""

    def __init__(self, gedrueckt, einschalten=None):
        self.einschalten = einschalten      # zusätzlich gerufen, wenn die Einschalttaste gedrückt wird
        from evdev import InputDevice, UInput, ecodes, list_devices
        self.gedrueckt, self.geraete, self.uhr = gedrueckt, [], None
        self.ersatz = UInput({ecodes.EV_KEY: [EINSCHALTTASTE]}, name="oriole-gespraech Einschalttaste")
        for p in list_devices():
            d = InputDevice(p)
            tasten = d.capabilities().get(ecodes.EV_KEY, [])
            # nur eingebaute Tasten, keine Bluetooth-Tastatur: die hätte mehr als diese drei
            if LAUTER in tasten and LEISER in tasten and set(tasten) <= {LEISER, LAUTER, EINSCHALTTASTE} and not d.active_keys():
                d.grab()
                self.geraete.append((d, GLibUnix.fd_add_full(0, d.fd, GLib.IOCondition.IN | GLib.IOCondition.HUP, self.lesen, d)))
            else:
                d.close()

    def lesen(self, _fd, zustand, d):
        if zustand & GLib.IOCondition.HUP:
            return GLib.SOURCE_REMOVE
        for e in d.read():
            if e.type != 1:
                continue
            if e.code == EINSCHALTTASTE:
                self.ersatz.write(1, e.code, e.value)
                self.ersatz.syn()
                if e.value == 1 and self.einschalten:
                    self.einschalten()
            elif e.value != 2:
                self.halten(None)
                if e.value:
                    um = 1 if e.code == LAUTER else -1
                    self.gedrueckt(um)
                    self.halten(um, HALTEN_AB)
        return GLib.SOURCE_CONTINUE

    def halten(self, um, ms=HALTEN_TAKT):
        if self.uhr:
            GLib.source_remove(self.uhr)
        self.uhr = GLib.timeout_add(ms, self.wiederholen, um) if um else None

    def wiederholen(self, um):
        self.uhr = None
        self.gedrueckt(um)
        self.halten(um)
        return GLib.SOURCE_REMOVE

    def zu(self):
        self.halten(None)
        for d, quelle in self.geraete:
            GLib.source_remove(quelle)
            d.close()           # löst auch das Abfangen
        self.geraete = []
        self.ersatz.close()


class Dienst:
    """verfolgt die Anrufe; Ton ab dem Wählen bzw. Annehmen, wach ab dem Klingeln"""

    def __init__(self, v):
        self.v, self.g, self.anrufe = v, Gespraech(), {}
        self.laut = self.still = self.ton = False
        self.sperre = self.tasten = self.abgefangen = None
        # Headset verbunden; vom Nutzer ans Handy geholt; laufende Anfrage, Wartezeit und stehender Ton (Abtastrate, NREC)
        self.headset = self.am_handy = False
        self.funk = self.anfrage = self.funk_uhr = None
        if os.path.exists(VORHER):      # beim letzten Mal mittendrin beendet
            with open(VORHER) as f:
                self.g.vorher = json.load(f)
            self.g.aus()
        self.v.register_object(PFAD, Gio.DBusNodeInfo.new_for_xml(XML).interfaces[0], self.aufruf, None, None)
        v.signal_subscribe(MM, MM + ".Call", "StateChanged", None, None, 0, lambda c, s, p, i, n, a: self.stand(p, a.unpack()[1]))
        v.signal_subscribe(MM, "org.freedesktop.DBus.Properties", "PropertiesChanged", None, MM + ".Call", 0,
                           lambda c, s, p, i, n, a: self.format(a.unpack()[1].get("AudioFormat")))
        v.signal_subscribe(MM, MM + ".Modem.Voice", "CallDeleted", None, None, 0, lambda c, s, p, i, n, a: self.stand(a.unpack()[0], 7))
        Gio.bus_watch_name_on_connection(v, MM, 0, lambda *_: self.suchen(), lambda *_: self.weg())
        v.signal_subscribe(HEADSET, HEADSET, None, HPFAD, None, 0, lambda c, s, p, i, n, a: self.headset_meldet(n, *a.unpack()))
        Gio.bus_watch_name_on_connection(v, HEADSET, 0, lambda *_: self.headset_rufen("Stand", None, lambda w: w and self.headset_meldet(
            "Verbunden", *w)), lambda *_: self.headset_meldet("Verbunden", False, ""))

    def suchen(self):
        def da(q, erg):
            try:
                alle = q.call_finish(erg).unpack()[0]
            except GLib.Error:
                return
            for o in alle.values():
                for p in o.get(MM + ".Modem.Voice", {}).get("Calls", []):
                    self.v.call(MM, p, "org.freedesktop.DBus.Properties", "Get", GLib.Variant("(ss)", (MM + ".Call", "State")),
                                None, 0, -1, None, lambda q, e, p=p: self.gelesen(q, e, p))
        self.v.call(MM, "/org/freedesktop/ModemManager1", "org.freedesktop.DBus.ObjectManager", "GetManagedObjects", None, None,
                    0, -1, None, da)

    def gelesen(self, q, erg, p):
        try:
            self.stand(p, q.call_finish(erg).unpack()[0])
        except GLib.Error:
            pass

    def format(self, f):
        """Bandbreite des Gesprächs, vom Modem gemeldet"""
        if f and f.get("rate"):
            self.g.bandbreite(f["rate"])

    # --- Headset
    def headset_rufen(self, methode, args=None, fertig=None):
        def da(q, erg):
            try:
                w = q.call_finish(erg).unpack()
            except GLib.Error as e:
                print("Headset, %s: %s" % (methode, e.message), flush=True)
                w = None
            if fertig:
                fertig(w)
        self.v.call(HEADSET, HPFAD, HEADSET, methode, args, None, Gio.DBusCallFlags.NO_AUTO_START, 20000, None, da)

    def headset_meldet(self, was, *werte):
        if was == "Verbunden":
            self.headset, self.am_handy = werte[0], False
            self.headset_ton() if self.headset else self.funk_weg()
        elif was == "TonWeg":               # am Headset auf „Handy“ gestellt
            self.am_handy = True
            self.funk_weg()
        elif was == "TonGewuenscht":        # am Headset zurückgeholt
            self.am_handy = self.laut = False
            self.headset_ton()
        elif was == "Lautstaerke" and self.funk:
            self.v.emit_signal(None, PFAD, NAME, "Lautstaerke", GLib.Variant("(uu)", werte))

    def headset_ton(self):
        """Ton zum Headset holen, falls es eins gibt und der Nutzer nichts anderes gewählt hat"""
        if not (self.ton and self.headset) or self.laut or self.am_handy or self.funk or self.anfrage or self.funk_uhr:
            return
        self.anfrage = nr = object()

        def da(w):
            if self.anfrage is not nr:      # inzwischen abgesagt
                return
            self.anfrage = None
            if w:
                self.funk_uhr = GLib.timeout_add(NACH_AUFBAU, self.funk_steht, w)
        self.headset_rufen("Ton", GLib.Variant("(b)", (True,)), da)

    def funk_steht(self, w):
        self.funk_uhr, self.funk = None, w
        self.wechseln()
        return GLib.SOURCE_REMOVE

    def funk_ende(self):
        if self.funk_uhr:
            GLib.source_remove(self.funk_uhr)
        self.funk = self.anfrage = self.funk_uhr = None

    def funk_aus(self):
        if self.funk or self.anfrage or self.funk_uhr:
            self.headset_rufen("Ton", GLib.Variant("(b)", (False,)))
        self.funk_ende()

    def funk_weg(self):
        """Verbindung ist schon weg"""
        stand = self.funk
        self.funk_ende()
        if stand and self.ton:
            self.wechseln()

    def wechseln(self):
        """Ausgang nach Wunsch und Lage einstellen"""
        try:
            self.g.umschalten("lautsprecher" if self.laut else "bluetooth" if self.funk else "hoerer", None if self.laut else self.funk)
        except OSError as e:
            print("Ausgang:", e, flush=True)
            if self.funk:                   # zurück ans Handy
                self.am_handy = True
                self.funk_aus()
                return self.wechseln()
        self.melden()

    def melden(self):
        self.v.emit_signal(None, PFAD, NAME, "Ausgang", GLib.Variant("(s)", (self.g.weg if self.ton else "",)))
        self.v.emit_signal(None, PFAD, NAME, "Geaendert", GLib.Variant("(bbb)", (self.ton, self.laut, self.still)))

    def taste(self, um):
        if self.g.weg == "bluetooth":
            self.headset_rufen("Lautstaerke", GLib.Variant("(i)", (um,)))
            return
        n = self.g.lauter(um)
        self.v.emit_signal(None, PFAD, NAME, "Lautstaerke", GLib.Variant("(uu)", (n + 1, 7)))

    def klingeln_stumm(self, *_):
        """wie Androids PhoneWindowManager: jede Taste stellt das Klingeln ab, die Einschalttaste wirkt dazu wie immer"""
        self.v.emit_signal(None, PFAD, NAME, "KlingelnStumm", None)

    def abfangen(self, wofuer):
        """None, "klingeln" oder "gespraech" """
        if wofuer == self.abgefangen:
            return
        if self.tasten:
            self.tasten.zu()
            self.tasten = None
            if self.abgefangen == "gespraech":
                self.g.merken()
        self.abgefangen = wofuer
        if wofuer == "klingeln" or (wofuer and self.g.modul):
            try:
                self.tasten = Tasten(self.taste) if wofuer == "gespraech" else Tasten(self.klingeln_stumm, self.klingeln_stumm)
            except (ImportError, OSError) as e:
                print("Lautstärketasten:", e, flush=True)

    def weg(self):
        self.anrufe.clear()
        self.stellen()

    def stand(self, p, z):
        if z in (0, 7):
            self.anrufe.pop(p, None)
        else:
            self.anrufe[p] = z
        self.stellen()

    def wach(self, an):
        """Schlaf verhindern, solange es klingelt oder gesprochen wird"""
        if not an and self.sperre is not None:
            os.close(self.sperre)
            self.sperre = None
        elif an and self.sperre is None:
            try:
                _, fds = self.v.call_with_unix_fd_list_sync(
                    "org.freedesktop.login1", "/org/freedesktop/login1", "org.freedesktop.login1.Manager", "Inhibit",
                    GLib.Variant("(ssss)", ("sleep", "Telefon", "Gespräch", "block")), None, 0, 2000, None, None)
                self.sperre = fds.get(0)
            except GLib.Error as e:
                print("Schlafsperre:", e.message, flush=True)

    def stellen(self):
        self.wach(bool(self.anrufe))
        ton = any(z in (1, 2, 4, 5) for z in self.anrufe.values())
        if ton and not self.ton:
            try:
                self.g.an("lautsprecher" if self.laut else "hoerer")
                self.g.stumm(self.still)
                self.ton = True
                print("Ton an", flush=True)
                self.headset_ton()
            except OSError as e:
                print("Ton geht nicht:", e, flush=True)
        elif self.ton and not ton:
            self.abfangen(None)
            self.g.aus()
            self.funk_aus()
            self.g.rate = 16000
            self.ton = False
            print("Ton aus", flush=True)
        self.abfangen("gespraech" if self.ton else "klingeln" if 3 in self.anrufe.values() else None)
        if not self.anrufe:
            self.laut = self.still = self.am_handy = False      # nächstes Gespräch beginnt am Hörer oder Headset mit offenem Mikrofon
        self.melden()

    def aufruf(self, v, sender, pfad, iface, methode, args, auftrag):
        if methode == "Lautsprecher":
            self.laut, self.am_handy = args.unpack()[0], False
            if self.ton:
                self.wechseln()
                self.funk_aus() if self.laut else self.headset_ton()
        elif methode == "Stumm":
            self.still = args.unpack()[0]
            if self.ton:
                self.g.stumm(self.still)
        if methode == "Stand":
            auftrag.return_value(GLib.Variant("(bbb)", (self.ton, self.laut, self.still)))
        elif methode == "Ausgang":
            auftrag.return_value(GLib.Variant("(s)", (self.g.weg if self.ton else "",)))
        else:
            auftrag.return_value(None)
            self.melden()


def dienst():
    global Gio, GLib
    from gi.repository import Gio, GLib, GLibUnix
    v = Gio.bus_get_sync(Gio.BusType.SYSTEM)
    schleife = GLib.MainLoop()
    d = Dienst(v)
    Gio.bus_own_name_on_connection(v, NAME, 0, None, lambda *_: schleife.quit())
    for s in (signal.SIGTERM, signal.SIGINT):
        GLibUnix.signal_add(GLib.PRIORITY_HIGH, s, schleife.quit)
    schleife.run()
    d.weg()


if __name__ == "__main__":
    if sys.argv[1:] == ["dienst"]:
        sys.exit(dienst())
    if len(sys.argv) < 3 or sys.argv[1] != "probe":
        sys.exit(__doc__)
    g = Gespraech()
    try:
        g.an(sys.argv[2] if len(sys.argv) > 3 else "hoerer")
        print("Sprachkanäle offen", flush=True)
        time.sleep(float(sys.argv[-1]))
    finally:
        g.aus()
