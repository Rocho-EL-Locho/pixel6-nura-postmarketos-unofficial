#!/bin/sh
# export-klang.sh <Ordner mit Androids /vendor>: Paketquellen von klang-google-oriole zusammenstellen (auf dem x1).
#
# /vendor stammt aus image-oriole-*.zip der Stock-Firmware (vendor.img, per debugfs „rdump / Ordner“ ausgepackt). Die Teile
# sind proprietär: nur privat verwenden, nie veröffentlichen. Die bionic-Grundlage kommt aus gnss-google-oriole. Die
# Sprachabstimmung rechnet fvsam.c gleich hier mit qemu-aarch64 aus.
set -eu
R="$(cd "$(dirname "$0")/.." && pwd)"; V=$1; P="$R/pmaports/device/testing/klang-google-oriole"
G="$R/pmaports/device/testing/gnss-google-oriole/android-gnss-root.tar.gz"
[ -s "$V/etc/waves_preset.mps" ] || { echo "$V/etc/waves_preset.mps fehlt" >&2; exit 1; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$P" "$T/g" "$T/root/system/bin" "$T/root/system/lib64" "$T/root/vendor/lib64" "$T/root/vendor/etc"
tar -xzf "$G" -C "$T/g"
W=$(dirname "$(find "$T/g" -maxdepth 3 -type d -name apex | head -1)"); B="$W/apex/com.android.runtime"
install -m 755 "$B/bin/linker64" "$T/root/system/bin/"
for l in libc libm libdl libdl_android; do install -m 644 "$B/lib64/bionic/$l.so" "$T/root/system/lib64/"; done
for l in liblog ld-android; do install -m 644 "$W/system/lib64/$l.so" "$T/root/system/lib64/"; done
install -m 644 "$W/vendor/lib64/libc++.so" "$T/root/system/lib64/"
install -m 644 "$V/lib64/libmahalcontroller.so" "$V/lib64/libAlgFx_HiFi3z.so" "$T/root/vendor/lib64/"
install -m 644 "$V/etc/waves_preset.mps" "$V/etc/waves_config.ini" "$T/root/vendor/etc/"
"$R/tools/audio/waves/bau.sh" "$T/root"; chmod 755 "$T/root/waves"
tar --sort=name --mtime='2026-01-01 00:00Z' --owner=0 --group=0 --numeric-owner -cf - -C "$T" root | gzip -n9 > "$P/android-klang-root.tar.gz"
# Sprachabstimmung: Hörer (0), Lautsprecher (32) und Bluetooth (67, 68) je Bandbreite
S="$T/s"; mkdir -p "$S" "$T/l"; cp -r "$T/root" "$S/root"; mkdir -p "$S/root/vendor/etc/aoc" "$T/l/sprache"
install -m 644 "$V/lib64/libfvsam_prm_parser.so" "$S/root/vendor/lib64/"; install -m 644 "$V"/etc/aoc/*.dat "$S/root/vendor/etc/aoc/"
"$R/tools/audio/waves/bau.sh" "$S/root" "$R/tools/audio/sprache/fvsam.c"
for g in 0 32 67 68; do for r in 8000 16000 32000 48000; do
	qemu-aarch64 -L "$S/root" -E LD_LIBRARY_PATH=/system/lib64:/vendor/lib64 "$S/root/fvsam" $g $r > "$T/l/sprache/$g-$r.bin"
done; done
tar --sort=name --mtime='2026-01-01 00:00Z' --owner=0 --group=0 --numeric-owner -cf - -C "$T/l" sprache | gzip -n9 > "$P/sprache.tar.gz"
cp "$R/tools/audio/sprache/sprache.py" "$R/tools/audio/waves/oriole-klang" "$R"/tools/audio/waves/paket/* "$P/"
ls -la "$P"
