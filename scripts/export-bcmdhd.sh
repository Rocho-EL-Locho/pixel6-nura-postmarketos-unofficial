#!/bin/sh
# Exportiert bcmdhd (Phase C.2) für pmaports: deterministischer Tarball des
# Google-Commits und die eigenen Änderungen als -p1-Diff (Endung .diff, damit
# default_prepare sie nicht auf den Kernel anwendet). Spec C.2, Abschnitt 3.1.
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"
B="$R/bcmdhd"
P="$R/pmaports/device/testing/linux-postmarketos-gs101"
C=3c27c64da28d46fdf0298e0956381cf6fac5d83d
K=$(printf %.8s "$C")
T="$P/bcmdhd4389-$K.tar.gz"
git -C "$B" archive --format=tar.gz --prefix="bcm4389-$K/" "$C" > "$T.neu"
if [ -f "$T" ] && cmp -s "$T" "$T.neu"; then rm "$T.neu"; else mv "$T.neu" "$T"; fi
git -C "$B" diff google-basis oriole > "$P/bcmdhd-oriole.diff"
sha256sum "$T" "$P/bcmdhd-oriole.diff"
