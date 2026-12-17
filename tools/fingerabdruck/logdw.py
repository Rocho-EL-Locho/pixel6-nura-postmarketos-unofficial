#!/usr/bin/python3 -I
"""logdw.py <Socket>: Meldungen der Androidprogramme (liblog, Socket logdw) als Text ausgeben.

Wie tools/modem/logdw.py, aber nur Textmeldungen: Der Dienstverwalter schickt zu jeder Anfrage einen
binären Sicherheitseintrag, der hier nur stört. STUFE (Umgebung, 2=V … 6=E) blendet Unwichtiges aus.
"""
import os, socket, struct, sys, time

TEXT = (0, 1, 3, 4)		# main, radio, system, crash
stufe = int(os.environ.get("STUFE", "2"))
pfad = sys.argv[1]
try:
	os.unlink(pfad)
except FileNotFoundError:
	pass
s = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 1 << 20)
s.bind(pfad)
os.chmod(pfad, 0o666)
while True:
	d = s.recv(65536)
	if len(d) < 13 or d[0] not in TEXT or d[11] < stufe:
		continue
	_, tid, sek, ns = struct.unpack_from("<BHII", d)
	teile = d[12:].split(b"\0")
	if teile[0] == b"linker":
		continue
	text = teile[1].decode("utf-8", "replace").rstrip() if len(teile) > 1 else ""
	print("%s.%03d %s %s: %s" % (time.strftime("%H:%M:%S", time.localtime(sek)), ns // 1000000,
	      "??VDIWEF"[d[11]] if d[11] < 8 else "?", teile[0].decode("utf-8", "replace"), text), flush=True)
