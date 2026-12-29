#!/bin/bash
# vm.sh <bzImage> <oriole-nfc> [neard]: oriole-nfc mit neard und einer nachgebildeten NTAG215-Karte in einer VM (docs/nfc/2026-12-29-nfc.md).
# Kernel: x86_64_defconfig + kvm_guest.config + NFC, NFC_NCI, NFC_VIRTUAL_NCI, NET_9P_VIRTIO, 9P_FS (alles =y). Braucht docker, qemu, KVM.
set -e
H=$(cd "$(dirname "$0")" && pwd); W=${NFC_VM:-/tmp/nfc-vm}
if [ ! -d "$W/vm" ]; then
  mkdir -p "$W"; c=$(docker run -d alpine:edge sleep 300)
  docker exec "$c" apk add -q neard dbus dbus-x11 python3 py3-gobject3 glib iproute2
  docker export "$c" | tar xf - -C "$W" --exclude='dev/*'; docker rm -f "$c" >/dev/null; mkdir -p "$W"/{vm,dev,proc,sys,run}
  echo '<busconfig><policy context="default"><allow own="*"/><allow send_destination="*"/><allow receive_sender="*"/></policy></busconfig>' > "$W/usr/share/dbus-1/system.d/test.conf"
fi
cp "$H"/{tagmodel.py,mocks.py,init.sh,ablauf.sh} "$2" "$W/vm/"; [ -z "$3" ] || install -m755 "$3" "$W/usr/libexec/nfc/neard"
timeout "${T:-75}" qemu-system-x86_64 -enable-kvm -cpu host -smp 2 -m 512 -nographic -no-reboot -kernel "$1" \
  -virtfs local,path="$W",mount_tag=root,security_model=none,readonly=on -net none \
  -append "root=root rootfstype=9p rootflags=trans=virtio,version=9p2000.L ro console=ttyS0 quiet panic=-1 init=/vm/init.sh" < /dev/null 2>&1 | tr -d '\r'
