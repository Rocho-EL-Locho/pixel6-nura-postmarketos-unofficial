#!/usr/bin/python3 -I
"""freigabe.py – Trustys Gatekeeper: bestätigt ein Geheimnis und stellt dafür eine Freigabe aus.

Der Fingerabdruckdienst lernt nur mit einer solchen Freigabe (hw_auth_token_t, von Trusty signiert) Finger an.
Bei Android ist das Geheimnis die PIN des Nutzers. Hier ist es ein Zufallswert, der nur root gehört: Wer Finger
anlernen darf, entscheidet Linux (polkit/fprintd), nicht der Gatekeeper.

  freigabe.py start                       gemeinsamen Schlüssel aushandeln (einmal je Start, bei Android keystore2)
  freigabe.py einrichten DATEI            neues Geheimnis anlegen und beim Gatekeeper eintragen
  freigabe.py freigabe DATEI SCHLUESSEL   Freigabe für den Wert aus generateChallenge (hexadezimal ausgeben)

Protokoll: AOSP system/core/trusty/{gatekeeper,keymaster}, system/gatekeeper, system/keymaster.
"""
import ctypes, json, os, struct, sys

TIPC = "/dev/trusty-ipc-dev0"
GATEKEEPER, KEYMASTER = b"com.android.trusty.gatekeeper", b"com.android.trusty.keymaster"
TIPC_IOC_CONNECT = 0x40087280
EINTRAGEN, PRUEFEN = 0, 1
FEHLER = {1: "ungültig", 2: "warten", 3: "unbekannt", 4: "Speicher", 5: "nicht umgesetzt"}


class Fehler(Exception):
	pass


class Unbekannt(Fehler):
	"""der Gatekeeper kennt den Nutzer nicht (mehr), sein Vermerk im RPMB fehlt"""


def puffer(b):
	return struct.pack("<I", len(b)) + b


def senden(port, nachricht):
	fd = os.open(TIPC, os.O_RDWR)
	try:
		libc = ctypes.CDLL(None, use_errno=True)
		if libc.ioctl(fd, ctypes.c_ulong(TIPC_IOC_CONNECT), ctypes.create_string_buffer(port)) < 0:
			raise Fehler(f"{port.decode()} nicht erreichbar: {os.strerror(ctypes.get_errno())}")
		os.write(fd, nachricht)
		return os.read(fd, 8192)
	finally:
		os.close(fd)


def anfrage(befehl, nutzer, inhalt):
	a = senden(GATEKEEPER, struct.pack("<III", befehl << 1, 0, nutzer) + inhalt)
	cmd, fehler, _n = struct.unpack("<III", a[:12])
	if cmd != befehl << 1 | 1:
		raise Fehler(f"unerwartete Antwort {cmd:#x}")
	if fehler:
		frist = struct.unpack("<I", a[12:16])[0] if fehler == 2 and len(a) >= 16 else 0
		raise (Unbekannt if fehler == 3 else Fehler)(f"Gatekeeper: {FEHLER.get(fehler, fehler)}" + (f", {frist} ms" if frist else ""))
	n = struct.unpack("<I", a[12:16])[0]
	return a[16:16 + n]


def keymaster(befehl, inhalt=b""):
	a = senden(KEYMASTER, struct.pack("<I", befehl << 2) + inhalt)
	cmd, fehler = struct.unpack("<Ii", a[:8])
	if cmd != befehl << 2 | 3:		# Antwort, letzter Teil
		raise Fehler(f"Keymaster: unerwartete Antwort {cmd:#x}")
	if fehler:
		raise Fehler(f"Keymaster: Befehl {befehl} meldet {fehler}")
	return a[8:]


def start():
	"""ISharedSecret wie keystore2, mit Trusty als einzigem Teilnehmer (ohne Titan M2)"""
	keymaster(18, struct.pack("<II", 170000, 202610))	# CONFIGURE: Stand der Stock-Firmware, gilt bis zum Neustart
	teil = keymaster(19)			# GET_HMAC_SHARING_PARAMETERS: Startwert, Zufallszahl
	return keymaster(20, struct.pack("<I", 1) + teil)	# COMPUTE_SHARED_HMAC


# eigene Nutzernummer: Android benutzt 0
def einrichten(datei, nutzer=20306):
	geheim = os.urandom(32)
	griff = anfrage(EINTRAGEN, nutzer, puffer(geheim) + puffer(b"") + puffer(b""))
	if not griff:
		raise Fehler("kein Griff erhalten")
	neu = datei + ".neu"
	with open(os.open(neu, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
		json.dump({"nutzer": nutzer, "geheim": geheim.hex(), "griff": griff.hex()}, f)
		f.flush()
		os.fsync(f.fileno())
	os.rename(neu, datei)
	return griff


def freigabe(datei, schluessel):
	with open(datei) as f:
		d = json.load(f)
	t = anfrage(PRUEFEN, d["nutzer"], struct.pack("<Q", schluessel & (1 << 64) - 1) +
		    puffer(bytes.fromhex(d["griff"])) + puffer(bytes.fromhex(d["geheim"])))
	if len(t) != 69:
		raise Fehler(f"Freigabe hat {len(t)} statt 69 Byte")
	if not any(t[37:]):
		raise Fehler("Freigabe ist nicht signiert (Keymaster antwortet nicht)")
	return t.hex()


if __name__ == "__main__":
	try:
		if sys.argv[1:] == ["start"]:
			start()
			print("gemeinsamer Schlüssel steht")
		elif sys.argv[1:2] == ["einrichten"] and len(sys.argv) == 3:
			g = einrichten(sys.argv[2])
			print(f"eingetragen, Griff {len(g)} Byte, Flags {struct.unpack('<Q', g[9:17])[0]}")
		elif sys.argv[1:2] == ["freigabe"] and len(sys.argv) == 4:
			print(freigabe(sys.argv[2], int(sys.argv[3], 0)))
		else:
			sys.exit(__doc__)
	except Fehler as e:
		sys.exit(str(e))
