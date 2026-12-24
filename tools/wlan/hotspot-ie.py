#!/usr/bin/env python3
"""hotspot-ie.py – zeigt, mit welcher Verschlüsselung der Hotspot läuft (nur lesend, als root).

Der WLAN-Chip baut sein Funksignal selbst aus wsec, wpa_auth und mfp; wpa_supplicant verschickt beim Anmelden sein eigenes
RSN-Element. Passt beides nicht zusammen, bricht das andere Gerät nach Nachricht 3 mit Grund 17 ab (2026-12-24).
Aufruf: hotspot-ie.py [Schnittstelle, Vorgabe wlan1] [bsscfg-Nummer, Vorgabe 2; wlan0 = 0 bzw. 1]
Das RSN-Element kommt aus dem Journal; dafür vor dem Start des Hotspots den DebugLevel von wpa_supplicant auf msgdump stellen:
  busctl set-property fi.w1.wpa_supplicant1 /fi/w1/wpa_supplicant1 fi.w1.wpa_supplicant1 DebugLevel s msgdump     (danach wieder info)
"""
import ctypes, fcntl, re, socket, struct, subprocess, sys
IF = sys.argv[1] if len(sys.argv) > 1 else 'wlan1'
BSS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
SIOCDEVPRIVATE, WLC_GET_VAR = 0x89F0, 262
CIPHER = {1: 'WEP40', 2: 'TKIP', 4: 'CCMP', 5: 'WEP104', 6: 'BIP-CMAC'}
AKM = {1: '802.1X', 2: 'PSK', 4: 'FT-PSK', 5: '802.1X-SHA256', 6: 'PSK-SHA256', 8: 'SAE', 9: 'FT-SAE'}
WSEC = {1: 'WEP', 2: 'TKIP', 4: 'CCMP', 0x40: 'SES'}
AUTH = {2: 'WPA1-802.1X', 4: 'WPA1-PSK', 0x40: '802.1X', 0x80: 'PSK', 0x8000: 'PSK-SHA256', 0x40000: 'SAE'}

def iovar(name):
	n = 512
	buf = ctypes.create_string_buffer(f'bsscfg:{name}'.encode() + b'\0' + struct.pack('<I', BSS), n)
	# struct wl_ioctl: cmd, buf, len, set (0 = lesen), used, needed; dahinter „driver“ (0 = Funkteil)
	ioc = ctypes.create_string_buffer(struct.pack('<IxxxxQIBxxxIII', WLC_GET_VAR, ctypes.addressof(buf), n, 0, 0, 0, 0) + bytes(16))
	with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
		fcntl.ioctl(s, SIOCDEVPRIVATE, struct.pack('16sQ16x', IF.encode(), ctypes.addressof(ioc)))
	return struct.unpack('<I', buf.raw[:4])[0]

def bits(v, namen):
	return '+'.join(n for b, n in namen.items() if v & b) or '-'

def rsn(e):
	namen, p = [CIPHER.get(e[5], '?')], 6
	for tab in (CIPHER, AKM):
		k = struct.unpack_from('<H', e, p)[0]
		namen.append('+'.join(tab.get(e[p + 5 + 4 * i], '?') for i in range(k)))
		p += 2 + 4 * k
	cap = struct.unpack_from('<H', e, p)[0]
	return f'Gruppe {namen[0]}, Paar {namen[1]}, Anmeldung {namen[2]}, PMF {("aus", "Pflicht?", "wahlweise", "Pflicht")[cap >> 6 & 3]}'

try:
	w, a, m = iovar('wsec'), iovar('wpa_auth'), iovar('mfp')
	print(f'Chip:           {bits(w, WSEC)}, Anmeldung {bits(a, AUTH)}, PMF {("aus", "wahlweise", "Pflicht")[m] if m < 3 else m}   (wsec {w:#x}, wpa_auth {a:#x}, mfp {m})')
except OSError as e:
	print(f'Chip:           {IF} antwortet nicht ({e.strerror}); läuft der Hotspot?')
j = subprocess.run(['journalctl', '-u', 'wpa_supplicant', '-b', '-o', 'cat', '--no-pager', '-g', 'Beacon tail'], capture_output=True, text=True).stdout
t = re.findall(r'Beacon tail - hexdump\(len=\d+\): ([0-9a-f ]+)', j)
if not t:
	sys.exit('wpa_supplicant: keine Aufzeichnung, siehe oben (DebugLevel msgdump)')
d = bytes.fromhex(t[-1])
wpa1 = False
while len(d) >= 2 and len(d) >= 2 + d[1]:
	i, e, d = d[0], d[2:2 + d[1]], d[2 + d[1]:]
	if i == 0x30: print('wpa_supplicant:', rsn(e))
	wpa1 |= i == 0xdd and e[:4] == b'\x00\x50\xf2\x01'
print('WPA1 dabei:    ', 'JA – das passt mit bcmdhd nicht zusammen' if wpa1 else 'nein')
