#!/usr/bin/env python3
"""Test für oriole-modem gegen ein nachgebildetes Modem: dbus-run-session -- python3 test_oriole_modem.py
Braucht ModemManagers XML (MODEM_XML) und mmcli. Läuft nur auf dem Sitzungsbus, ohne Netzbefehle."""
import importlib.machinery
import importlib.util
import os
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import tty

H = os.path.dirname(os.path.realpath(__file__))
T = tempfile.mkdtemp()
os.makedirs(T + "/sms")
oem, oem_dienst = os.openpty()      # Nebenkanal (/dev/oem_ipc1)
tty.setraw(oem_dienst)
os.environ["MODEM_OEM"] = os.ttyname(oem_dienst)
os.environ.update(MODEM_TESTBUS="1", MODEM_SMS=T + "/sms", MODEM_MERKER=T + "/merker", MODEM_STAND=T + "/stand", MODEM_SIMMERKER=T + "/sim", MODEM_APPS="mmcli",
                  DBUS_SYSTEM_BUS_ADDRESS=os.environ["DBUS_SESSION_BUS_ADDRESS"])
sys.dont_write_bytecode = True
sys.path.insert(0, H)
import sms  # noqa: E402

a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
log, gesendet, antworten = [], [], {"funk": 0}


def ind(mid, d):
    b.send(struct.pack("<BBHH", 2, 0, mid, 8 + len(d)) + b"\0\0" + d)


def deliver(nummer, text, **k):
    r = []
    for s in sms.schreiben(nummer, text, 9):
        i = 2 + 2 + (s[2] + 1) // 2
        p = bytes([0, s[0] & 0x40]) + s[2:i] + bytes([k.get("pid", 0), s[i + 1]]) + bytes.fromhex("62211291730040") + s[i + 2:]
        r.append(bytes([7, len(p)]) + p)
    return r


def anruf(nr, zustand, gegenstelle):
    g = ("<sip:%s@ims.example;user=phone>" % gegenstelle).encode() if gegenstelle else b""
    f = struct.pack("<H", len(g)) + g
    return bytes([1, 0, nr, zustand, 0, 1, 0, 0, 0]) + bytes(2) + bytes(2) + f + bytes(3) + f


def modem():
    while True:
        m = b.recv(70000)
        if not m:
            return
        _, _, mid, n, kz, _, _ = struct.unpack_from("<BBHHIBB", m)
        assert n == len(m), (hex(mid), n, len(m))
        log.append(mid)
        d, r, danach = m[12:], b"", None
        if mid == 0x800:
            antworten["funk"] = d[0]
            danach = lambda: (ind(0x802, struct.pack("<I", d[0])), ind(0x70E, b""))  # noqa: E731
        elif mid in (0x700, 0x701):
            an = antworten["funk"] == 2
            r = bytes([1 if an else 0, 0, 14, 14]) + bytes(60)
        elif mid == 0x702:
            r = b"26201#" + b"Telekom.de".ljust(32, b"\0") + b"Telekom.de".ljust(64, b"\0") + bytes(5)
        elif mid == 0x900:
            w = [0x7FFFFFFF] * 49
            w[16], w[17] = 106, 5
            r = struct.pack("<H49i", 4, *w)
        elif mid == 0x108:
            r = bytes.fromhex("0807919471016700000000000000")[:13]
        elif mid == 0x100:
            l = d[26 - 12]
            gesendet.append(d[27 - 12:27 - 12 + l])
            assert d[1] == 8 and d[2:10] == bytes.fromhex("0791947101670000"), d[:12].hex()
            r = bytes([len(gesendet)]) + bytes(252)
        elif mid == 0x600:
            if d[0] == 2:
                assert d[3] == 1 and d[4:7] == b"ims"
                antworten["ims"] = 1
            e = bytearray(0xF0)
            e[2], e[3], e[4] = d[0], 2, 3
            e[5:9], e[9:25] = bytes([10, 1, 2, 3]), bytes.fromhex("2a01059812345678") + bytes(7) + b"\1"
            e[0x19], e[0x1A:0x1E], e[0x1E:0x2E] = 3, bytes([10, 74, 210, 210]), bytes.fromhex("2a0105980000") + bytes(9) + b"\5"
            e[0x7F:0x83] = struct.pack("<I", 1500)
            r = bytes(e)
            antworten["apn"] = d[4:104].split(b"\0")[0] if d[0] != 2 else antworten.get("apn")
        elif mid == 0x602:
            e = bytearray(0x118)
            e[2], e[3] = (3, 2) if not antworten.get("ims") else (2, 2)
            e[9:25], e[0x4F:0x5F] = b"\x20" * 16, b"\x21" * 16
            r = b"\1" + bytes(e)
        elif mid == 0xD1B:
            assert n == 12 + 260 and d[0] == 8 and d[1:9] == bytes.fromhex("0791947101670000"), d[:12].hex()
            gesendet.append(d[14:14 + d[13]])
            r = struct.pack("<I", len(gesendet)) + bytes(249)
        elif mid == 0xD08:
            danach = lambda: ind(0xD05, bytes([2, 3]) + bytes(10))  # noqa: E731
        elif mid == 0xD00:
            antworten["gewaehlt"] = d[5:5 + d[3]].decode()
            danach = lambda: (ind(0xD04, anruf(0, 2, antworten["gewaehlt"])), ind(0xD04, anruf(0, 3, antworten["gewaehlt"])),  # noqa: E731
                              ind(0xD04, anruf(0, 0, antworten["gewaehlt"])))
        elif mid == 0xD02:
            danach = lambda: ind(0xD04, anruf(1, 0, "+491710000009"))  # noqa: E731
        elif mid == 0xD03:
            antworten["aufgelegt"] = bytes(d[:3])
            danach = lambda: ind(0xD04, anruf(d[0], 6, ""))  # noqa: E731
        elif mid == 0x601:
            antworten["abgebaut"] = antworten.get("abgebaut", b"") + d[:1]
            danach = lambda: ind(0x604, b"\0")  # noqa: E731
        b.send(struct.pack("<BBHHIBB", 1, 0, mid, 12 + len(r), kz, 0, 0) + r)
        if danach:
            danach()


def lade():
    ld = importlib.machinery.SourceFileLoader("om", H + "/oriole-modem")
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader("om", ld))
    ld.exec_module(m)
    m.kanal_oeffnen = lambda: os.dup(a.fileno())

    def at(c, sek=8):
        if c == "AT+CFUN=4" and not antworten.get("sim"):
            antworten["sim"] = 1
            i = bytearray(207)
            for o, t in ((0x0C, b"89490200001234567890"), (0x21, b"262011234567890"), (0x42, b"Telekom.de")):
                i[o:o + len(t)] = t
            i[0x41] = 2
            ind(0x4602, bytes(i[8:]))
            ind(0x4601, struct.pack("<II", 1, 0))
        return {"AT+CGSN": "\r\nIMEI 1: 350000000000006\r\n", "ATI": "g5123b-test"}.get(c)
    m.at = at
    m.sit.manifest = lambda *x: (2, 3, "ab" * 20)
    return m


def mmcli(*x):
    r = subprocess.run(("mmcli",) + x, capture_output=True, text=True, env=dict(os.environ, LC_ALL="C.UTF-8"), timeout=40)
    return r.stdout + r.stderr


def bis(f, sek=20):
    e = time.monotonic() + sek
    while time.monotonic() < e:
        if f():
            return True
        time.sleep(0.2)
    return False


def pruefung():
    try:
        open(T + "/stand", "w").write("ONLINE")
        for n, x in enumerate(deliver("+491710000000", "alte SMS")):
            open(T + "/sms/sms-%d.bin" % n, "wb").write(struct.pack("<BBHH", 2, 0, 0x10C, 0) + b"\0\0" + x)
        assert bis(lambda: "registered" in mmcli("-m", "0")), mmcli("-m", "0")
        t = mmcli("-m", "0")
        for w in ("Telekom.de", "26201", "lte", "64%", "g5123b-test", "350000000000006", "home", "rmnet0 (net)"):
            assert w in t, (w, t)
        assert antworten["abgebaut"] == b"\3", antworten
        assert "262011234567890" in mmcli("-i", "0"), mmcli("-i", "0")
        assert "alte SMS" in mmcli("-s", "0"), mmcli("-s", "0")
        # Empfang, mehrteilig in falscher Reihenfolge; erst gesichert, dann bestätigt
        for x in deliver("+491710000001", "Grüße " * 40)[::-1]:
            ind(0x10C, x)
        assert bis(lambda: log.count(0x102) == 2 and "SMS/1" in mmcli("-m", "0", "--messaging-list-sms")), log
        assert "Grüße " * 10 in mmcli("-s", "1").replace("\n", ""), mmcli("-s", "1")
        # stille SMS: bestätigt, aber nicht gezeigt
        ind(0x10C, deliver("+491710000002", "still", pid=0x40)[0])
        assert bis(lambda: log.count(0x102) == 3)
        assert "SMS/2" not in mmcli("-m", "0", "--messaging-list-sms")
        # Senden und Zustellbericht
        o = mmcli("-m", "0", "--messaging-create-sms=text='Hallo ä',number='+491710000003',delivery-report-request=yes")
        assert "SMS/2" in o, o
        assert "successfully sent" in mmcli("-s", "2", "--send"), mmcli("-s", "2")
        assert gesendet[0] == sms.schreiben("+491710000003", "Hallo ä", 0, True)[0], gesendet
        assert "sent" in mmcli("-s", "2")
        p = bytes.fromhex("0006") + bytes([1]) + bytes.fromhex("0C91947100000030") + bytes.fromhex("6221129173004062211291830040") + b"\0"
        ind(0x10D, bytes([7, len(p)]) + p)
        assert bis(lambda: "2026-12-21T19:38" in mmcli("-s", "2")), mmcli("-s", "2")
        # Löschen: ins Archiv
        assert "successfully deleted" in mmcli("-m", "0", "--messaging-delete-sms=1")
        assert len(os.listdir(T + "/sms/archiv")) >= 2, os.listdir(T + "/sms/archiv")
        # App holt die SMS ab und wird gleich beendet (hier mmcli): die SMS kommt wieder
        assert bis(lambda: "SMS/3" in mmcli("-m", "0", "--messaging-list-sms")), mmcli("-m", "0", "--messaging-list-sms")
        assert "Grüße " * 10 in mmcli("-s", "3").replace("\n", ""), mmcli("-s", "3")
        # Daten
        o = mmcli("-m", "0", "--simple-connect=apn=internet.telekom,ip-type=ipv4v6")
        assert "successfully connected" in o, o
        assert antworten["apn"] == b"internet.telekom"
        t = mmcli("-b", "0")
        for w in ("rmnet0", "192.0.2.1", "10.74.210.210", "2a01:598:1234:5678::1", "connected: yes", "1500"):
            assert w in t, (w, t)
        assert "connected" in mmcli("-m", "0")
        # Abbruch durch das Netz
        ind(0x604, b"\0")
        assert bis(lambda: "connected: no" in mmcli("-b", "0")), mmcli("-b", "0")
        assert "successfully connected" in mmcli("-m", "0", "--simple-connect=apn=internet.telekom")
        assert "successfully disconnected" in mmcli("-m", "0", "--simple-disconnect")
        # Funk aus und an
        assert "successfully disabled" in mmcli("-m", "0", "-d") and bis(lambda: "disabled" in mmcli("-m", "0"))
        assert antworten["funk"] == 1
        assert "successfully enabled" in mmcli("-m", "0", "-e") and bis(lambda: "registered" in mmcli("-m", "0"))
        # Anrufe: gewählt, gesprochen, aufgelegt; angenommen; abgelehnt
        assert bis(lambda: 0xD08 in log and om.D.ims_stand == "an")
        horcher = subprocess.Popen(["gdbus", "monitor", "--session", "--dest", "org.freedesktop.ModemManager1"], stdout=subprocess.PIPE, text=True)
        time.sleep(1)
        o = mmcli("-m", "0", "--voice-create-call=number=+491710000008")
        assert "Call/0" in o, o
        time.sleep(0.5)
        horcher.terminate()     # GNOME Calls wählt erst, wenn CallAdded kommt
        assert "Voice.CallAdded (objectpath '/org/freedesktop/ModemManager1/Call/0'" in horcher.stdout.read()
        assert "successfully started" in mmcli("-o", "0", "--start") and bis(lambda: "active" in mmcli("-o", "0")), mmcli("-o", "0")
        assert antworten["gewaehlt"] == "+491710000008"
        assert bis(lambda: 0xA0A in log and 0xA05 in log)
        assert "successfully hung up" in mmcli("-o", "0", "--hangup") and bis(lambda: "terminated" in mmcli("-o", "0"))
        assert antworten["aufgelegt"] == b"\0\1\0"
        ind(0xD01, bytes([1, 0, 1]) + struct.pack("<H", 17) + b"tel:+491710000009")
        assert bis(lambda: "ringing-in" in mmcli("-o", "1")), mmcli("-m", "0", "--voice-list-calls")
        t = mmcli("-o", "1")
        assert "+491710000009" in t and "incoming" in t, t
        assert "successfully accepted" in mmcli("-o", "1", "--accept") and bis(lambda: "active" in mmcli("-o", "1")), mmcli("-o", "1")
        assert "successfully" in mmcli("-o", "1", "--hangup") and bis(lambda: "terminated" in mmcli("-o", "1"))
        ind(0xD01, bytes([1, 0, 2]) + struct.pack("<H", 17) + b"tel:+491710000009")
        assert bis(lambda: "ringing-in" in mmcli("-o", "2"))
        assert "successfully" in mmcli("-o", "2", "--hangup") and bis(lambda: "terminated" in mmcli("-o", "2"))
        assert antworten["aufgelegt"] == b"\2\1\2", antworten
        assert "successfully" in mmcli("-m", "0", "--voice-delete-call=2")
        # Signalmeldung: übernommen, ohne nachzufragen
        w = [0x7FFFFFFF] * 49
        w[16], w[17] = 120, 9
        n = len(log)
        ind(0x906, struct.pack("<H49i", 4, *w))
        assert bis(lambda: om.D.bus.get(om.MODEM, "Modem.Signal", "Lte")["rsrp"].unpack() == -120)
        time.sleep(0.6)
        assert log[n:] == [], log[n:]
        # Temperatur des Modems: Anfrage beantworten, sonst wiederholt es sie
        os.write(oem, bytes.fromhex("0801150a0000001dab000000520c0a0a0a080800108094021801"))
        assert os.read(oem, 100) == bytes.fromhex("0802150a0000001dab00000052021200")
        # Aufwachen mit dunklem Display: erst filtern lassen, wenn es angeht
        dunkel = [True]
        om.display_aus, om.D.sperren = lambda: dunkel[0], lambda: None
        n = len(log)
        om.GLib.idle_add(lambda: (om.D.schlaf(True), False)[1])
        assert bis(lambda: 0x928 in log[n:])
        n = len(log)
        om.GLib.idle_add(lambda: (om.D.schlaf(False), False)[1])
        time.sleep(1.5)
        assert 0x928 not in log[n:], log[n:]
        dunkel[0] = False
        assert bis(lambda: 0x928 in log[n:])
        # Modem verschwindet
        b.shutdown(socket.SHUT_RDWR)
        assert bis(lambda: "No modems" in mmcli("-L")), mmcli("-L")
        print("alles in Ordnung", flush=True)
        os._exit(0)
    except BaseException as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print("FEHLER", repr(e)[:1500], flush=True)
        os._exit(1)


threading.Thread(target=modem, daemon=True).start()
om = lade()
threading.Thread(target=pruefung, daemon=True).start()
om.haupt()
