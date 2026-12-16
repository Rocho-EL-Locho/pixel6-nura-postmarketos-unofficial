#!/bin/sh
# bau.sh <Zielordner>: libprop.so für bionic ohne NDK bauen (clang, lld)
set -e
Z=${1:-.}; H=$(dirname "$0"); T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
A="--target=aarch64-linux-android37 -nostdlib -shared -fPIC -fuse-ld=lld -Wl,-z,max-page-size=16384"
: > "$T/leer.c"; clang $A -Wl,-soname,libc.so -o "$T/libc.so" "$T/leer.c"
clang $A -O2 -Wall -Wno-incompatible-library-redeclaration -ffreestanding -fno-stack-protector -Wl,-soname,libprop.so \
	-Wl,--no-as-needed -L"$T" -lc -Wl,--unresolved-symbols=ignore-all -o "$Z/libprop.so" "$H/libprop.c"
