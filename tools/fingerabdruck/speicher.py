#!/usr/bin/python3 -I
"""speicher.py – Trustys Speicher bedienen (eigener Ersatz für Androids storageproxyd).

  speicher.py rpmb                      Zählerstand und Größe des RPMB lesen (verändert nichts)
  speicher.py rpmb-abzug DATEI          RPMB lesen und als Datei sichern (verändert nichts)
  speicher.py dienst --daten ORDNER [--echt]   Anfragen aus Trusty beantworten

Ohne --echt ist der Dienst im Trockenlauf: RPMB-Schreibbefehle und das Setzen des RPMB-Schlüssels werden
abgelehnt, Dateien werden nur im Speicher verändert. Trusty schützt seine Dateien mit einem Zähler im RPMB,
der sich nicht zurückdrehen lässt; deshalb nie --echt mit einer Kopie von persist/ss benutzen.

Protokoll: AOSP trusty/lib/interface/storage, system/core/trusty/storage/proxy.
"""
import argparse, ctypes, fcntl, os, struct, sys, time

BSG = "/dev/bsg/0:0:0:49476"			# W-LUN 0xc144 = RPMB (Android: /dev/sg1)
TIPC = "/dev/trusty-ipc-dev0"
PORT = b"com.android.trusty.storage.proxy"
TIPC_IOC_CONNECT = 0x40087280			# _IOW('r', 0x80, char *)
SG_IO = 0x2285
KOPF = struct.Struct("<IIIIiI")			# cmd, op_id, flags, size, result, reserviert
DELETE, OPEN, CLOSE, READ, WRITE, GET_SIZE, SET_SIZE, RPMB, _, _, _, MAX_SIZE = (n << 1 for n in range(1, 13))
OK, GENERIC, NOT_VALID, UNIMPL, ACCESS, NOT_FOUND, EXIST = range(7)
NAMEN = {DELETE: "löschen", OPEN: "öffnen", CLOSE: "schließen", READ: "lesen", WRITE: "schreiben",
	 GET_SIZE: "größe", SET_SIZE: "größe setzen", RPMB: "rpmb", MAX_SIZE: "maximalgröße"}
R_KEY, R_ZAEHLER, R_WRITE, R_READ, R_ERGEBNIS = range(1, 6)
R_LESEND = (R_ZAEHLER, R_READ, R_ERGEBNIS)	# nur diese Anfragen lassen das RPMB unverändert


def log(*a):
	print(time.strftime("%H:%M:%S"), *a, flush=True)


def melde_bereit():
	"""systemd (Type=notify)"""
	ziel = os.environ.get("NOTIFY_SOCKET")
	if ziel:
		import socket
		with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as k:
			k.sendto(b"READY=1", "\0" + ziel[1:] if ziel[0] == "@" else ziel)


def wach(datei):
	try:
		with open("/sys/power/" + datei, "w") as f:
			f.write("fp_rpmb")
	except OSError:
		pass


class SgIoV4(ctypes.Structure):
	_fields_ = [(n, ctypes.c_int32 if n == "guard" else ctypes.c_uint32) for n in ("guard", "protocol", "subprotocol", "request_len")] + [
		("request", ctypes.c_uint64), ("request_tag", ctypes.c_uint64),
		("request_attr", ctypes.c_uint32), ("request_priority", ctypes.c_uint32),
		("request_extra", ctypes.c_uint32), ("max_response_len", ctypes.c_uint32),
		("response", ctypes.c_uint64),
		("dout_iovec_count", ctypes.c_uint32), ("dout_xfer_len", ctypes.c_uint32),
		("din_iovec_count", ctypes.c_uint32), ("din_xfer_len", ctypes.c_uint32),
		("dout_xferp", ctypes.c_uint64), ("din_xferp", ctypes.c_uint64),
		("timeout", ctypes.c_uint32), ("flags", ctypes.c_uint32), ("usr_ptr", ctypes.c_uint64),
		("spare_in", ctypes.c_uint32), ("driver_status", ctypes.c_uint32),
		("transport_status", ctypes.c_uint32), ("device_status", ctypes.c_uint32),
		("retry_delay", ctypes.c_uint32), ("info", ctypes.c_uint32), ("duration", ctypes.c_uint32),
		("response_len", ctypes.c_uint32), ("din_resid", ctypes.c_int32), ("dout_resid", ctypes.c_int32),
		("generated_tag", ctypes.c_uint64), ("spare_out", ctypes.c_uint32), ("padding", ctypes.c_uint32)]


assert ctypes.sizeof(SgIoV4) == 160


class Rpmb:
	def __init__(self):
		self.fd = os.open(BSG, os.O_RDWR)

	def _befehl(self, raus=None, rein=0):
		n = len(raus) if raus else rein
		cdb = ctypes.create_string_buffer(struct.pack(">BBHHIBB", 0xB5 if raus else 0xA2, 0xEC, 1, 0, n, 0, 0), 12)
		puffer = ctypes.create_string_buffer(raus, n) if raus else ctypes.create_string_buffer(n)
		sinn = ctypes.create_string_buffer(64)
		h = SgIoV4(guard=ord("Q"), request_len=12, request=ctypes.addressof(cdb), max_response_len=64,
			   response=ctypes.addressof(sinn), timeout=20000)
		if raus:
			h.dout_xfer_len, h.dout_xferp = n, ctypes.addressof(puffer)
		else:
			h.din_xfer_len, h.din_xferp = n, ctypes.addressof(puffer)
		fcntl.ioctl(self.fd, SG_IO, h)
		return h, puffer.raw, sinn.raw

	def sende(self, sicher, normal, lesen):
		"""Wie send_ufs_rpmb_req: gesicherter Schreibteil, Anfrage, Antwort. Rückgabe: Antwortrahmen oder None."""
		for teil, versuche in ((sicher, 2), (normal, 1 if sicher else 4)):
			if not teil:
				continue
			for _ in range(versuche):
				h, _p, sinn = self._befehl(raus=teil)
				if not (h.driver_status | h.transport_status | h.device_status):
					break
				log(f"rpmb: Befehl endet mit {h.device_status:#x}/{h.transport_status:#x}/{h.driver_status:#x} {sinn[:18].hex()}")
				if (sinn[0] & 0x7f) >= 0x72:
					s = sinn[1] & 15, sinn[2]
				else:
					s = sinn[2] & 15, sinn[12]
				if s != (6, 0x29):	# nur nach „UNIT ATTENTION, Reset“ wiederholen
					return None
			else:
				return None
		if not lesen:
			return b""
		h, daten, sinn = self._befehl(rein=lesen)
		if h.driver_status | h.transport_status | h.device_status:
			log(f"rpmb: Lesen endet mit {h.device_status:#x} {sinn[:18].hex()}")
			return None
		return daten

	@staticmethod
	def rahmen(art, adresse=0, anzahl=0):
		return bytes(484) + os.urandom(16) + struct.pack(">IHHHH", 0, adresse, anzahl, 0, art)

	def zaehler(self):
		r = self.sende(b"", self.rahmen(R_ZAEHLER), 512)
		z, _a, _n, erg, art = struct.unpack(">IHHHH", r[500:512])
		return z, erg, art

	def lies(self, adresse, anzahl=1):
		r = self.sende(b"", self.rahmen(R_READ, adresse, anzahl), 512 * anzahl)
		if r is None:
			return None, None
		erg = [struct.unpack(">H", r[i * 512 + 508:i * 512 + 510])[0] for i in range(anzahl)]
		return b"".join(r[i * 512 + 228:i * 512 + 484] for i in range(anzahl)), erg[0]


def rpmb_groesse(r):
	tief, hoch = 0, 65536
	while tief < hoch:
		m = (tief + hoch) // 2
		_d, erg = r.lies(m)
		if erg == 0:
			tief = m + 1
		else:
			hoch = m
	return tief


class Datei:
	"""Datei, deren Änderungen im Trockenlauf nur im Speicher liegen."""

	def __init__(self, pfad, echt, anlegen):
		self.pfad, self.echt, self.neu = pfad, echt, {}
		self.fd = None
		if echt:
			neu = anlegen and not os.path.exists(pfad)
			self.fd = os.open(pfad, os.O_RDWR | (os.O_CREAT if anlegen else 0), 0o600)
			if neu:
				v = os.open(os.path.dirname(pfad), os.O_RDONLY)
				os.fsync(v)
				os.close(v)
		elif os.path.exists(pfad):
			self.fd = os.open(pfad, os.O_RDONLY)
		elif not anlegen:
			raise FileNotFoundError(2, "fehlt", pfad)
		self.laenge = os.fstat(self.fd).st_size if self.fd is not None else 0
		self.puffer = None if echt else bytearray(os.pread(self.fd, self.laenge, 0) if self.fd is not None else b"")

	def lies(self, pos, n):
		if not self.echt:
			return bytes(self.puffer[pos:pos + n])
		return os.pread(self.fd, n, pos)

	def schreibe(self, pos, daten):
		if not self.echt:
			if len(self.puffer) < pos + len(daten):
				self.puffer.extend(bytes(pos + len(daten) - len(self.puffer)))
			self.puffer[pos:pos + len(daten)] = daten
			return
		while daten:
			n = os.pwrite(self.fd, daten, pos)
			pos, daten = pos + n, daten[n:]

	def groesse(self, n=None):
		if n is None:
			return len(self.puffer) if not self.echt else os.fstat(self.fd).st_size
		if self.echt:
			os.ftruncate(self.fd, n)
		elif n <= len(self.puffer):
			del self.puffer[n:]
		else:
			self.puffer.extend(bytes(n - len(self.puffer)))

	def sichern(self):
		if self.echt:
			os.fsync(self.fd)


class Dienst:
	def __init__(self, daten, echt, rpmb=None):
		self.daten, self.echt, self.dateien, self.naechste, self.offen = daten, echt, {}, 1, {}
		self.rpmb = rpmb or Rpmb()
		self.gesamt, self.lesezeilen = {}, bool(os.environ.get("LESEN"))

	def zaehle(self, was):
		self.gesamt[was] = self.gesamt.get(was, 0) + 1
		return self.gesamt[was]

	def name(self, roh):
		n = roh.rstrip(b"\0").decode("ascii")
		if n.startswith("/") or ".." in n.split("/") or not n:
			raise PermissionError(13, "unzulässiger Name", n)
		return n

	def bearbeite(self, cmd, flags, p):
		if cmd == 0x1E:		# Googles Erweiterung: Trusty ist bereit; storageproxyd antwortet ohne Inhalt mit „in Ordnung“
			melde_bereit()
			return OK, b""
		if cmd not in NAMEN:	# auch 0x1a (checkpointing_get_state), das storageproxyd ohne vold ebenso ablehnt
			log(f"unbekannter Befehl {cmd:#x}, Flags {flags:#x}, {p[:32].hex()}")
			return UNIMPL, b""
		if flags & 2:		# PRE_COMMIT: alles Bisherige muss auf der Platte sein, auch und gerade vor dem RPMB
			for d in self.dateien.values():
				d.sichern()
		if cmd == RPMB:
			return self.rpmb_anfrage(p)
		if cmd == OPEN:
			art, n = struct.unpack("<I", p[:4])[0], self.name(p[4:])
			pfad = os.path.join(self.daten, n)
			if art & 2 and os.path.exists(pfad):
				raise FileExistsError(17, "gibt es schon", n)
			d = self.dateien.get(n)
			if d is None:
				d = self.dateien[n] = Datei(pfad, self.echt, art & 1)
			if art & 4:
				d.groesse(0)
			h = self.naechste
			self.naechste += 1
			self.offen[h] = d
			log(f"öffnen {n!r} Art {art} → {h}, {d.groesse()} Byte")
			return OK, struct.pack("<I", h)
		if cmd == DELETE:
			n = self.name(p[4:])
			log(f"löschen {n!r}" + ("" if self.echt else " (nur gemerkt)"))
			self.dateien.pop(n, None)
			if self.echt:
				os.unlink(os.path.join(self.daten, n))
			return OK, b""
		if cmd == READ:
			h, n, pos = struct.unpack("<IIQ", p)
			if n > 4096:
				return NOT_VALID, b""
			self.zaehle(f"lesen {self.offen[h].pfad}")
			if self.lesezeilen:
				log(f"lesen {self.offen[h].pfad} ab {pos}, {n} Byte")
			return OK, self.offen[h].lies(pos, n)
		if cmd == WRITE:
			pos, h, _r = struct.unpack("<QII", p[:16])
			d = self.offen[h]
			if self.zaehle(f"schreiben {d.pfad}") <= 5 or not self.echt:
				log(f"schreiben {d.pfad} ab {pos}, {len(p) - 16} Byte" + ("" if self.echt else " (nur im Speicher)"))
			d.schreibe(pos, p[16:])
			if flags & 4:
				for x in self.dateien.values():
					x.sichern()
			return OK, b""
		h = struct.unpack("<I", p[8:12] if cmd == SET_SIZE else p[:4])[0]
		d = self.offen[h]
		if cmd == CLOSE:
			d.sichern()
			del self.offen[h]
			return OK, b""
		if cmd == GET_SIZE:
			return OK, struct.pack("<Q", d.groesse())
		if cmd == SET_SIZE:
			d.groesse(struct.unpack("<Q", p[:8])[0])
			return OK, b""
		if cmd == MAX_SIZE:		# Vorgabe von storageproxyd ohne -m
			return OK, struct.pack("<Q", 0x10000000000)
		return UNIMPL, b""

	def rpmb_anfrage(self, p):
		sicher, normal, lesen, _r = struct.unpack("<IIII", p[:16])
		p = p[16:]
		if len(p) != sicher + normal or (sicher | normal | lesen) % 512 or lesen > 4096:
			return NOT_VALID, b""
		arten = [struct.unpack(">HH", p[i + 504:i + 506] + p[i + 510:i + 512]) for i in range(0, len(p), 512)]
		schreibend = sicher or any(a not in R_LESEND for _adr, a in arten)
		if schreibend:
			was = "SCHLÜSSEL SETZEN" if any(a == R_KEY for _x, a in arten) else "schreiben"
			log(f"rpmb {was}: Block {arten[0][0]}, {sicher // 512} Rahmen" + ("" if self.echt else " → abgelehnt"))
			if not self.echt or was != "schreiben":	# den Schlüssel setzt dieser Dienst nie
				return GENERIC, b""
		elif self.zaehle("rpmb lesen") <= 40:
			log("rpmb lesen:", arten)
		# wie Android nicht zwischen Befehl und Antwort einschlafen
		wach("wake_lock")
		try:
			r = self.rpmb.sende(p[:sicher], p[sicher:], lesen)
		finally:
			wach("wake_unlock")
		return (GENERIC, b"") if r is None else (OK, r)

	def lauf(self):
		fd = os.open(TIPC, os.O_RDWR)
		name = ctypes.create_string_buffer(PORT)
		# der Zeiger wird als Argument gebraucht, nicht als Puffer
		libc = ctypes.CDLL(None, use_errno=True)
		if libc.ioctl(fd, ctypes.c_ulong(TIPC_IOC_CONNECT), name) < 0:
			e = ctypes.get_errno()
			raise OSError(e, os.strerror(e))
		log("verbunden mit", PORT.decode(), "ECHT" if self.echt else "Trockenlauf")
		while True:
			m = os.read(fd, 8192)
			if len(m) < KOPF.size:
				log("Verbindung beendet")
				return
			cmd, op, flags, groesse, _e, _r = KOPF.unpack(m[:KOPF.size])
			if groesse != len(m):
				log(f"Länge passt nicht: {groesse} statt {len(m)}")
				return
			try:
				erg, antwort = self.bearbeite(cmd, flags, m[KOPF.size:])
			except FileNotFoundError:
				erg, antwort = NOT_FOUND, b""
			except FileExistsError:
				erg, antwort = EXIST, b""
			except PermissionError as e:
				erg, antwort = ACCESS, b""
				log(f"{NAMEN.get(cmd, cmd)}: {e}")
			except (OSError, KeyError, struct.error, UnicodeDecodeError) as e:
				erg, antwort = GENERIC, b""
				log(f"{NAMEN.get(cmd, cmd)}: {e!r}")
			if erg:
				log(f"{NAMEN.get(cmd, hex(cmd))} → Fehler {erg}")
			os.write(fd, KOPF.pack(cmd | 1, op, flags, KOPF.size + len(antwort), erg, 0) + antwort)


def main():
	a = argparse.ArgumentParser()
	s = a.add_subparsers(dest="was", required=True)
	s.add_parser("rpmb")
	s.add_parser("rpmb-abzug").add_argument("datei")
	d = s.add_parser("dienst")
	d.add_argument("--daten", required=True)
	d.add_argument("--echt", action="store_true")
	o = a.parse_args()
	if o.was == "rpmb":
		r = Rpmb()
		z, erg, art = r.zaehler()
		print(f"Zähler {z}, Ergebnis {erg:#x}, Antwort {art:#x}, {rpmb_groesse(r)} Blöcke zu 256 Byte")
	elif o.was == "rpmb-abzug":
		r = Rpmb()
		n, z = rpmb_groesse(r), r.zaehler()[0]
		with open(os.open(o.datei, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
			for i in range(0, n, 8):
				k = min(8, n - i)
				daten, erg = r.lies(i, k)
				if erg != 0:
					sys.exit(f"Block {i}: Ergebnis {erg}")
				f.write(daten)
		print(f"{n} Blöcke, Zähler {z}")
	else:
		x = Dienst(o.daten, o.echt)
		try:
			x.lauf()
		finally:
			log("Summe:", x.gesamt)


if __name__ == "__main__":
	main()
