#!/usr/bin/env python3
# vendorboot-dtb.py <vendor_boot.img> <neu.dtb> <ausgabe.img>: Kopie eines vendor_boot.img (Header v4) mit ersetztem
# Gerätebaum. Nur für RAM-Tests (fastboot stage <ausgabe.img>; fastboot boot boot.img).
import struct, sys
src, dtbf, out = sys.argv[1:4]
d = open(src, "rb").read(); neu = open(dtbf, "rb").read()
if d[:8] != b"VNDRBOOT" or struct.unpack("<I", d[8:12])[0] != 4:
	sys.exit("kein vendor_boot v4")
ps = struct.unpack("<I", d[12:16])[0]; vrs = struct.unpack("<I", d[24:28])[0]
o = 28 + 2048 + 4 + 16
hs, dtbs = struct.unpack("<2I", d[o:o + 8])
vrts, vrten, vrtes, bcs = struct.unpack("<4I", d[o + 16:o + 32])
al = lambda x: (x + ps - 1) // ps * ps
o_vr = al(hs); o_dtb = o_vr + al(vrs); o_tab = o_dtb + al(dtbs); o_bc = o_tab + al(vrts)
kopf = bytearray(d[:o_vr]); kopf[o + 4:o + 8] = struct.pack("<I", len(neu))
pad = lambda b: b + b"\0" * (al(len(b)) - len(b))
neu_img = bytes(kopf) + d[o_vr:o_dtb] + pad(neu) + d[o_tab:o_bc] + d[o_bc:o_bc + al(bcs)]
open(out, "wb").write(neu_img)
print(f"{out}: DTB {dtbs} -> {len(neu)} Byte, Datei {len(d)} -> {len(neu_img)}")
