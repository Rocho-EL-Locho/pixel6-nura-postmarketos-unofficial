#!/bin/sh
# umgebung-bauen.sh <Ordner mit vendor/ und system/> <Ziel.tar.gz>
# Android-Umgebung für den Fingerabdruck (Trusty-Lader, Goodix-Dienst) aus dem Factory-Image bauen.
# Grundlage (bionic, Dienstverwalter) ist die Umgebung von gnss-google-oriole. Die Androidteile sind proprietär:
# nur privat verwenden, nie veröffentlichen. Braucht das Android-NDK r27c unter quellen/werkzeuge/.
set -eu
R="$(cd "$(dirname "$0")/../.." && pwd)"; Q=$(cd "$1" && pwd); Z=$(readlink -f "$2"); H="$R/tools/fingerabdruck"
G="$R/pmaports/device/testing/gnss-google-oriole/android-gnss-root.tar.gz"
CC=$R/quellen/werkzeuge/android-ndk-r27c/toolchains/llvm/prebuilt/linux-x86_64/bin/aarch64-linux-android30-clang
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir "$T/g" "$T/root"; tar -xzf "$G" -C "$T/g"
W=$(dirname "$(find "$T/g" -maxdepth 3 -type d -name apex | head -1)")
cp -a "$W/apex" "$W/system" "$W/vendor" "$T/root/"
cd "$T/root"
rm -rf vendor/bin vendor/etc/gnss vendor/firmware
mkdir -p vendor/bin/hw vendor/lib64 vendor/firmware vendor/etc/vintf system/etc/vintf dev proc sys data
for p in trusty_apploader toybox_vendor hw/android.hardware.biometrics.fingerprint-service.goodix; do
	install -m755 "$Q/vendor/bin/$p" vendor/bin/$p
done
install -m644 "$Q/vendor/firmware/g6.app" vendor/firmware/
$CC -O2 -Wall -o vendor/bin/fp-bruecke "$H/fp-bruecke.c" -ldl
$CC -O2 -Wall -shared -fPIC -Wl,-soname,libfpprop.so -o vendor/lib64/libfpprop.so "$H/libfpprop.c"
# servicemanager nennt diesen Pfad als Lader
mkdir -p system/bin/bootstrap; ln -sf /system/bin/linker64 system/bin/bootstrap/linker64
# Dienste, die der Dienstverwalter annehmen soll: nur diese
cat > vendor/etc/vintf/manifest.xml <<'X'
<manifest version="9.0" type="device" target-level="7">
    <hal format="aidl">
        <name>android.hardware.biometrics.fingerprint</name>
        <version>3</version>
        <fqname>IFingerprint/default</fqname>
    </hal>
    <hal format="aidl">
        <name>android.hardware.power</name>
        <fqname>IPower/default</fqname>
    </hal>
    <hal format="aidl">
        <name>com.google.hardware.pixel.display</name>
        <version>4</version>
        <fqname>IDisplay/default</fqname>
    </hal>
</manifest>
X
cat > system/etc/vintf/manifest.xml <<'X'
<manifest version="9.0" type="framework">
    <hal format="aidl">
        <name>android.frameworks.sensorservice</name>
        <fqname>ISensorManager/default</fqname>
    </hal>
</manifest>
X
# libbinder_ndk gehört zu system: die Fassung aus vendor spräche mit /dev/vndbinder
rm -f vendor/lib64/libbinder.so; install -m644 "$Q/system/system/lib64/libbinder.so" system/lib64/
# Bibliotheken: alles nachziehen, was gebraucht wird; erst aus vendor, sonst aus system (LLNDK)
neu=1
while [ $neu = 1 ]; do
	neu=0
	for l in $(find . -type f \( -path './vendor/*' -o -path './system/*' \) -exec readelf -d {} + 2>/dev/null | sed -n 's/.*(NEEDED).*\[\(.*\)\]/\1/p' | sort -u); do
		[ -e vendor/lib64/$l ] || [ -e system/lib64/$l ] || [ -L system/lib64/$l ] && continue
		if [ -f "$Q/vendor/lib64/$l" ]; then install -m644 "$Q/vendor/lib64/$l" vendor/lib64/$l; neu=1
		elif [ -f "$Q/system/system/lib64/$l" ]; then install -m644 "$Q/system/system/lib64/$l" system/lib64/$l; neu=1
		else echo "fehlt: $l" >&2; fi
	done
done
tar --sort=name --mtime='2026-01-01 00:00Z' --owner=0 --group=0 --numeric-owner -cf - -C "$T" root | gzip -n9 > "$Z"
ls -la "$Z"
