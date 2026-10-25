#!/bin/sh
# Quelldatei des Pakets gcam-google-oriole erzeugen (Kamera K.5c). Läuft auf dem Baurechner
# (NDK r27c unter quellen/werkzeuge/, Stock-HAL unter stock/kamera-tuning/apex-camhal/).
#  1. gcam-AE-Dienst (tools/gcam-ae/gcam-ae-dienst.c) mit dem NDK bauen
#  2. libgcam_ae.so aus der Stock-Firmware dazulegen (proprietär, nur im privaten pmaports)
#  3. HDRnet-Gewichte (LTM) aus dem entschleierten Modell 0 von libgoog_catpipe.so
#     (stock/kamera-tuning/hdrnet/modell0_frozen_graph.pb) mit tools/hdrnet/hdrnet_gewichte.py
#  4. PDAF-Dienst (tools/pdaf/pdaf-dienst.c, K.6e) und die Attrappen (tools/pdaf/attrappen.sh) bauen,
#     libgoog_pdaf2_core.so dazulegen (proprietär)
#  5. deterministischen Tarball gcam-oriole.tar.gz + Units ins Paketverzeichnis legen
# Danach: pmbootstrap checksum gcam-google-oriole && pmbootstrap build --lax gcam-google-oriole
set -eu
R=$(cd "$(dirname "$0")/.." && pwd)
CC=$R/quellen/werkzeuge/android-ndk-r27c/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang
LIB=$R/stock/kamera-tuning/apex-camhal/lib64/libgcam_ae.so
PDAF=$R/stock/kamera-tuning/apex-camhal/lib64/libgoog_pdaf2_core.so
ZIEL=$R/pmaports/device/testing/gcam-google-oriole
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT

"$CC" -O2 -Wall -Wextra -I"$R/tools/gcam-ae" -o "$W/gcam-ae-dienst" "$R/tools/gcam-ae/gcam-ae-dienst.c"
chmod 755 "$W/gcam-ae-dienst"
install -m644 "$LIB" "$W/libgcam_ae.so"
python3 -I "$R/tools/hdrnet/hdrnet_gewichte.py" "$R/stock/kamera-tuning/hdrnet/modell0_frozen_graph.pb" \
	"$W/hdrnet0.hdrw" > /dev/null
chmod 644 "$W/hdrnet0.hdrw"
"$CC" -O2 -Wall -Wextra -I"$R/tools/pdaf" -o "$W/pdaf-dienst" "$R/tools/pdaf/pdaf-dienst.c"
chmod 755 "$W/pdaf-dienst"
sh "$R/tools/pdaf/attrappen.sh" "$CC" "$W/pdaf-attrappen"
chmod 755 "$W/pdaf-attrappen" "$W"/pdaf-attrappen/*.so
install -m644 "$PDAF" "$W/libgoog_pdaf2_core.so"

mkdir -p "$ZIEL"
tar --sort=name --mtime='2026-10-25 00:00Z' --owner=0 --group=0 --numeric-owner \
	-C "$W" -cf - gcam-ae-dienst hdrnet0.hdrw libgcam_ae.so libgoog_pdaf2_core.so pdaf-attrappen \
	pdaf-dienst | gzip -n -9 > "$ZIEL/gcam-oriole.tar.gz"
install -m644 "$R/tools/gcam-ae/gcam-ae.socket" "$R/tools/gcam-ae/gcam-ae.service" \
	"$R/tools/pdaf/pdaf.socket" "$R/tools/pdaf/pdaf.service" "$ZIEL/"
sha256sum "$ZIEL/gcam-oriole.tar.gz"
