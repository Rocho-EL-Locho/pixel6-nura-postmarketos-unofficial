#!/bin/sh
# abgleich.sh: usf.py gegen Googles USF-Server aus libusf.so prüfen (x1/zweitrechner, qemu-aarch64 + clang nötig).
# Voraussetzung: quellen/usf-rea/root/ mit linker64 und libusf.so samt Abhängigkeiten (tools/aoc-fw-rea/usf-vorbereiten.sh).
set -e
H=$(cd "$(dirname "$0")" && pwd); W=$(cd "$H/../../.." && pwd)/quellen/usf-rea/root; B=${TMPDIR:-/tmp}/usf-server
clang --target=aarch64-linux-android35 -O1 -Wall -fPIE -fno-stack-protector -mno-outline-atomics -nostdlib -fuse-ld=lld -pie \
  -Wl,-dynamic-linker,/system/bin/linker64 -Wl,--allow-shlib-undefined -Wl,-z,max-page-size=4096 \
  -Wl,--export-dynamic-symbol=__android_log_print -Wl,--export-dynamic-symbol=_ZNSt3__15mutex4lockEv \
  -o "$B" "$H/usf-server.c" "$W/system/lib64/libusf.so" "$W/system/lib64/libc.so"
export USF_SERVER="qemu-aarch64 -L $W -E LD_LIBRARY_PATH=$W/system/lib64 $B"
for t in test_usf.py test_sensoren.py; do python3 -W ignore "$H/../$t" "$@"; done
