#!/bin/sh
# export-cpif.sh: cpif/ (Googles Modemtreiber, Telefonie M.2) als deterministischen
# Tarball ins Kernelpaket legen. Nur der eingecheckte Stand (HEAD).
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"
P="${1:-$R/pmaports/device/testing/linux-postmarketos-gs101}"
git -C "$R" diff --quiet HEAD -- cpif || { echo "cpif/ hat nicht eingecheckte Änderungen" >&2; exit 1; }
git -C "$R" archive --format=tar --mtime="$(git -C "$R" log -1 --format=%cI -- cpif)" --prefix=cpif/ HEAD:cpif | gzip -n9 > "$P/cpif-oriole.tar.gz"
sha512sum "$P/cpif-oriole.tar.gz"
