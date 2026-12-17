# SPDX-License-Identifier: GPL-3.0-or-later
"""Sprachmodul (Fortemedia) im AoC für Gespräche einstellen: Abstimmung, Lautstärketabelle und Lautstärkestufe (Pixel 6, als root).

Ablauf und Aufbau wie Androids audio_fortemedia_aoc.so (update_voice_call, send_rx_tuning) und audio.platform.aoc.so
(aoc_send_voice_process_info, aoc_send_rtc_voice_tuning, aoc_send_voice_volume_table, aoc_set_voice_vol; REA 2026-12-17).
Block 19 = ABLOCK_MODEM, Komponente 3 = Fortemedia. Daten: sprache/<Gerät>-<Bandbreite>.bin, erzeugt mit fvsam.c aus Androids
/vendor/etc/aoc/*.dat. Die Tabelle hat 7 Stufen (ro.config.vc_call_vol_steps), je etwa 4,4 dB.
"""
import errno
import os
import select
import struct
import time

ORDNER = os.path.join(os.path.dirname(os.path.realpath(__file__)), "sprache")
HOERER, LAUTSPRECHER = 0, 32            # Gerätekennung in HANDSET.dat und HANDSFREE.dat
# BLUETOOTH.dat: 67, wenn das Headset Echo und Geräusche selbst unterdrückt (AT+NREC=0), sonst 68 (remap_to_fvsam_dev)
BLUETOOTH, BLUETOOTH_NREC = 67, 68
MIKROFONE = {HOERER: 2, LAUTSPRECHER: 3, BLUETOOTH: 1, BLUETOOTH_NREC: 1}
STUFEN = 7
RING, BLOCK, FORTE, MCPS = 0x4000, 19, 3, 31
PARAMETER, MASSE = 0xD1, 0xD2           # CMD_AUDIO_OUTPUT_SET_PARAMETER(_BULK)
SATZ, TABELLE, STUFE = 0x10, 0x11, 0x12


def steuerkanal(frist=1.5):
    """Der Kanal lässt sich nur einmal öffnen: warten, falls gerade der andere Dienst sendet (oriole-klang, oriole-gespraech)"""
    ende = time.monotonic() + frist
    while True:
        try:
            return os.open("/dev/acd-audio_output_tuning", os.O_RDWR | os.O_NONBLOCK | os.O_CLOEXEC)
        except OSError as e:
            if e.errno != errno.EBUSY or time.monotonic() > ende:
                raise
            time.sleep(0.005)


class Sprachmodul:
    def __init__(self):
        self.zaehler = 0

    def befehl(self, nummer, rest, daten=None):
        steuer = tx = None
        try:
            steuer = steuerkanal()
            try:
                while os.read(steuer, RING):    # alte Antworten verwerfen wie der HAL
                    pass
            except BlockingIOError:
                pass
            if daten is not None:
                tx = os.open("/dev/acd-audio_bulk_tx", os.O_WRONLY | os.O_NONBLOCK | os.O_CLOEXEC)
                if len(daten) > RING or os.write(tx, daten.ljust(RING, b"\0")) != RING:
                    raise OSError("Ring nimmt die Daten nicht an")
            self.zaehler = (self.zaehler + 1) & 0xFF
            os.write(steuer, struct.pack("<BBHHh", 0, self.zaehler, 8 + len(rest), nummer, 0) + rest)
            ende = time.monotonic() + 2
            while (frist := ende - time.monotonic()) > 0:
                if select.select([steuer], [], [], frist)[0]:
                    a = os.read(steuer, RING)
                    if len(a) >= 8 and struct.unpack_from("<H", a, 4)[0] == nummer:
                        status = struct.unpack_from("<h", a, 6)[0]
                        if status:
                            raise OSError("AoC lehnt Befehl 0x%x ab: %d" % (nummer, status))
                        return
            raise OSError("AoC antwortet nicht auf 0x%x" % nummer)
        finally:
            for fd in (steuer, tx):
                if fd is not None:
                    os.close(fd)

    def setzen(self, komponente, schluessel, wert):
        self.befehl(PARAMETER, struct.pack("<BBII", BLOCK, komponente, schluessel, wert))

    def masse(self, daten):
        self.befehl(MASSE, struct.pack("<BBIII", BLOCK, FORTE, 0, 0, len(daten)), daten)

    def satz(self, daten):
        self.masse(struct.pack("<HHII", 2, len(daten) + 12, SATZ, len(daten)) + daten)

    @staticmethod
    def lesen(geraet, rate):
        with open("%s/%d-%d.bin" % (ORDNER, geraet, rate), "rb") as f:
            d = f.read()
        kennung, tx, rx, tab, anzahl, zusatz, _ = struct.unpack_from("<4s6I", d)
        if kennung != b"FVS1" or len(d) != 28 + tx + rx + tab or anzahl != STUFEN:
            raise OSError("Sprachabstimmung %d-%d unbrauchbar" % (geraet, rate))
        o = 28
        return d[o:o + tx], d[o + tx:o + tx + rx], d[o + tx + rx:], anzahl, zusatz

    def einstellen(self, geraet, rate, stufe):
        """alles, was Android beim Beginn eines Gesprächs und beim Wechsel Hörer/Lautsprecher sendet"""
        tx, rx, tab, anzahl, zusatz = self.lesen(geraet, rate)
        self.setzen(MCPS, 0, 0)         # volle Rechenleistung während des Umstellens
        # struct voice_process_info: u16 0, u16 Länge, u32 Schlüssel 0x10, u32 Länge der Daten, dann nur Bandbreite und Mikrofonzahl belegt
        info = bytearray(struct.pack("<HHII", 0, 0x20, 0x10, 0x14) + b"\xff" * 20)
        struct.pack_into("<H", info, 0x12, rate & 0xFFFF)
        struct.pack_into("<H", info, 0x18, MIKROFONE[geraet])
        self.masse(bytes(info))
        self.satz(tx)
        self.satz(rx)
        self.masse(struct.pack("<HHIIII", 0, len(tab) + 0x14, TABELLE, len(tab) + 8, anzahl, zusatz) + tab)
        self.stufe(stufe)
        if rate < 48000 and not (rate in (16000, 32000) and MIKROFONE[geraet] >= 3):
            self.setzen(MCPS, 1, 0)

    def stufe(self, n):
        self.setzen(FORTE, STUFE, min(max(n, 0), STUFEN - 1))
