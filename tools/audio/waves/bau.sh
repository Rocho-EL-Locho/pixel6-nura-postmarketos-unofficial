#!/bin/sh
# bau.sh <Zielordner> [Quelle.c]: waves (oder die Quelle) für bionic ohne NDK bauen (clang, lld), wie tools/modem/bau.sh
set -e
Z=${1:-.}; H=$(dirname "$0"); Q=${2:-$H/waves.c}; N=$(basename "$Q" .c); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
A="--target=aarch64-linux-android37 -nostdlib -fPIC -fuse-ld=lld -Wl,-z,max-page-size=16384"
: > "$T/leer.c"
for l in c dl; do clang $A -shared -Wl,-soname,lib$l.so -o "$T/lib$l.so" "$T/leer.c"; done
cat > "$T/start.S" <<'S'
	.globl _start
_start:
	mov x29, #0
	mov x30, #0
	mov x0, sp
	mov x1, #0
	adrp x2, main
	add x2, x2, :lo12:main
	adrp x3, felder
	add x3, x3, :lo12:felder
	bl __libc_init
	brk #1
	.bss
	.balign 16
felder:	.space 64
S
clang $A -pie -O2 -Wall -Wno-incompatible-library-redeclaration -ffreestanding -fno-stack-protector \
	-Wl,-dynamic-linker,/system/bin/linker64 -Wl,--no-as-needed -L"$T" -lc -ldl -Wl,--unresolved-symbols=ignore-all \
	-o "$Z/$N" "$Q" "$T/start.S"
