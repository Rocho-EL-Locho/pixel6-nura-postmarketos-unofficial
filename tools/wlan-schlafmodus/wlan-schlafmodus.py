#!/usr/bin/env python3
# Pixel 6 (S.1b): bcmdhd-Schlafmodus über den Android-Privatbefehl SETSUSPENDMODE –
# wie Android bei Display aus: ARP-Offload, DTIM-Sparen, Multicast-/Paketfilter in der
# Firmware. Aufruf als root: wlan-schlafmodus.py 1|0 [schnittstelle]
import ctypes
import fcntl
import socket
import struct
import sys

SIOCDEVPRIVATE_1 = 0x89F1	# bcmdhd: SIOCDEVPRIVATE + 1 = wl_android_priv_cmd


def main():
	wert = sys.argv[1] if len(sys.argv) > 1 else '1'
	schnittstelle = sys.argv[2] if len(sys.argv) > 2 else 'wlan0'
	befehl = f'SETSUSPENDMODE {wert}'.encode()
	gesamt = 512
	puffer = ctypes.create_string_buffer(befehl, gesamt)
	# struct android_wifi_priv_cmd { char *buf; int used_len; int total_len; }
	priv = ctypes.create_string_buffer(
		struct.pack('=Qii', ctypes.addressof(puffer), len(befehl) + 1, gesamt), 16)
	ifreq = struct.pack('16sQ16x', schnittstelle.encode(), ctypes.addressof(priv))
	with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
		fcntl.ioctl(s.fileno(), SIOCDEVPRIVATE_1, ifreq)
	print(puffer.value.decode(errors='replace'))


if __name__ == '__main__':
	main()
