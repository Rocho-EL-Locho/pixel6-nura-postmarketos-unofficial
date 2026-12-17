#!/bin/sh
# export-finger.sh [Ordner mit vendor/ und system/]: Paketquellen von finger-google-oriole zusammenstellen (auf dem x1).
# Die Androidteile sind proprietär: nur privat verwenden, nie veröffentlichen. Auszug aus dem Factory-Image:
#   debugfs -R "rdump / <Ordner>/vendor" vendor.img; debugfs -R "rdump / <Ordner>/system" system.img
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"; Q=${1:-$R/quellen/fp-rea}; P="$R/pmaports/device/testing/finger-google-oriole"
sh "$R/tools/fingerabdruck/umgebung-bauen.sh" "$Q" "$P/android-finger-root.tar.gz"
cp "$R/pmaports/device/testing/gnss-google-oriole/dummy.pol" "$P/"
for f in oriole-finger oriole-finger-punkt freigabe.py haptik.py speicher.py logdw.py fp-umgebung fp-speicher; do cp "$R/tools/fingerabdruck/$f" "$P/"; done
cp "$R"/tools/fingerabdruck/paket/* "$P/"
cd "$P"; python3 - <<'X'
import hashlib, re
s = open("APKBUILD").read()
q = re.search(r'source="\n(.*?)\n"', s, re.S)[1].split()
h = "".join(f"{hashlib.sha512(open(f, 'rb').read()).hexdigest()}  {f}\n" for f in q)
open("APKBUILD", "w").write(re.sub(r'sha512sums="\n.*?"', lambda m: 'sha512sums="\n' + h + '"', s, flags=re.S))
X
ls -la "$P"
