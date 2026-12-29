"""NCI model for /dev/virtual_nci: an NFC chip with an NTAG215 that comes and goes (file /run/tag: present or not)"""
import fcntl, os, select, sys, threading, time
P = "/run/tag"
mem = bytearray(135 * 4)
mem[0:16] = bytes([4, 1, 2, 0x8f, 3, 4, 5, 6, 4, 0x48, 0, 0, 0xe1, 0x10, 0x3e, 0])
def ndef(b): mem[16:16 + len(b) + 3] = bytes([3, len(b)]) + b + b"\xfe"
def uri(code, rest): return bytes([0xd1, 1, len(rest) + 1, 0x55, code]) + rest
def text(t, lang=b"de"): return bytes([0xd1, 1, len(t) + 1 + len(lang), 0x54, len(lang)]) + lang + t
def tlv(t, b): return bytes([t >> 8, t & 255, len(b) >> 8, len(b) & 255]) + b
cred = tlv(0x100e, tlv(0x1026, b"\1") + tlv(0x1045, b"Testnetz") + tlv(0x1003, b"\0\x20") + tlv(0x100f, b"\0\x08") + tlv(0x1027, b"testtest1") + tlv(0x1020, b"\xff" * 6))
wsc = bytes([0xd2, 23, len(cred)]) + b"application/vnd.wfa.wsc" + cred
kinds = {"wifi": wsc, "url": uri(4, b"example.org/a?b=1&c=<b>2"), "text": text("Grüße vom Tag".encode()), "js": uri(0, b"javascript:alert(1)"),
         "empty": b"\xd0\0\0", "keep": None}
fd = os.open("/dev/virtual_nci", os.O_RDWR)
polling = active = up = False
log = open("/run/model.log", "w", buffering=1)
def put(*h):
    os.write(fd, bytes(h))
def tag():
    global active
    active = True
    u = [4, 1, 2, 3, 4, 5, 6]
    put(0x61, 5, 0x17, 1, 1, 2, 0, 0xff, 1, 12, 0x44, 0, 7, *u, 1, 0, 0, 0, 0, 0)
lock = threading.Lock()
def watch():
    global present
    last = None
    while True:
        time.sleep(0.03)
        with lock:
            try: present = open(P).read().strip()
            except OSError: present = ""
            if present != last:
                if present and kinds.get(present): ndef(kinds[present])
                last = present
            if polling and present and not active: tag()
present = ""
threading.Thread(target=watch, daemon=True).start()
def handle(c):
    global polling, active
    log.write(c.hex() + "\n")
    op = c[0] << 8 | c[1]
    if op == 0x2000: put(0x40, 0, 1, 0); put(0x60, 0, 9, 2, 1, 0x20, 2, 4, 5, 1, 21, 0x99); polling = active = False
    elif op == 0x2001: put(0x40, 1, 22, 0, 0x1f, 0xe, 3, 0, 2, 0, 2, 0xff, 0xff, 1, 0, 1, 4, 1, 0, 2, 0, 3, 0, 0x80, 0)
    elif op == 0x2002: put(0x40, 2, 2, 0, 0)
    elif op == 0x2100: put(0x41, 0, 1, 0)
    elif op == 0x2103: put(0x41, 3, 1, 0); polling = True; active = False
    elif op == 0x2106:
        put(0x41, 6, 1, 0)
        if active: put(0x61, 6, 2, c[3], 0)
        active = False; polling = c[3] == 3
    elif c[0] == 0:
        d = c[3:]
        put(0x60, 6, 3, 1, 0, 1)
        if not present: put(0x60, 8, 2, 0xb2, 0); return
        if d[0] == 0x30:
            a = d[1] * 4; b = bytes(mem[a:a + 16]).ljust(16, b"\0"); put(0, 0, 17, *b, 0)
        elif d[0] == 0xa2: mem[d[1] * 4:d[1] * 4 + 4] = d[2:6]; put(0, 0, 2, 0x0a, 0)
        else: log.write("? " + d.hex() + "\n"); put(0, 0, 2, 0, 0)
    else: log.write("?? " + c.hex() + "\n")
while True:
    c = os.read(fd, 258)
    time.sleep(0.005)
    if c:
        with lock: handle(c)
