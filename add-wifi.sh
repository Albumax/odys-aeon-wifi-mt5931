#!/bin/bash
# Build the MT5931 Wi-Fi driver on a Linux PC (Debian/Ubuntu/WSL) and install it.
#   bash add-wifi.sh                     build only -> wifi-ready/
#   sudo bash add-wifi.sh /mnt/card      build and copy into the SD card's system mounted there
#   bash add-wifi.sh root@ADDRESS        build and copy over SSH (your own key)
# FIRMWARE=/path/WIFI_RAM_CODE uses another firmware, for example the one of your own Android (/system/etc/firmware/WIFI_RAM_CODE)
# Needs: git curl xz-utils patch make clang lld llvm flex bison bc python3 libelf-dev libssl-dev
# The driver source and the chip's firmware are fetched from Rockchip's public kernel tree; they are not part of this repository.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd); W=${WORK:-$PWD/wifi-work}; C=$PWD/wifi-ready; V=7.2.9; TARGET=${1:-}
K=${KERNEL_DIR:-}          # folder with kernel.patch and aeon.config; otherwise looked for next to this one
for k in "$K" "$D/../odys-aeon-kernel"; do [ -n "$k" ] && [ -f "$k/kernel.patch" ] && K=$(cd "$k" && pwd) && break; done
[ -f "$K/kernel.patch" ] || { echo "odys-aeon-kernel folder not found: set KERNEL_DIR=/path"; exit 1; }
for p in git curl xz patch make clang ld.lld flex bison bc python3; do command -v $p >/dev/null || command -v "$p-${LLVM_NO:-19}" >/dev/null || { echo "missing program: $p"; exit 1; }; done
S=$(clang -dumpversion 2>/dev/null | cut -d. -f1 || true); S=${LLVM_NO:-$S}; command -v "clang-$S" >/dev/null && L=-$S || L=1
mkdir -p "$W" "$C"; cd "$W"
# 1. kernel, same patch and settings as the published kernel.img
if [ ! -e k/.ready ]; then
	[ -f linux-$V.tar.xz ] || curl -fL -o linux-$V.tar.xz "https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-$V.tar.xz"
	rm -rf k; mkdir k; tar -C k --strip-components=1 -xJf linux-$V.tar.xz; patch -d k -p1 -s < "$K/kernel.patch"; touch k/.ready
fi
km() { make -s -C "$W/k" O="$W/o" ARCH=arm LLVM=$L LOCALVERSION= -j"$(nproc)" "$@"; }
mkdir -p o; km allnoconfig >/dev/null; (cd k && ARCH=arm LLVM=$L scripts/kconfig/merge_config.sh -m -O "$W/o" "$W/o/.config" "$K/aeon.config" >/dev/null); km olddefconfig; km modules_prepare
# 2. MediaTek's driver, fixed version
H=d08bfac2cc274fe8a0d9b9c6a640886fc5bb3857; Y=drivers/net/wireless/mt5931
if [ ! -d r/$Y ]; then
	rm -rf r; git init -q r; git -C r remote add o https://github.com/linux-rockchip/linux-rockchip.git; git -C r sparse-checkout set $Y
	git -C r fetch -q --depth 1 --filter=blob:none o $H; git -C r checkout -q FETCH_HEAD
fi
rm -rf m; cp -r r/$Y m; find m -type f \( -name '*.c' -o -name '*.h' \) -exec sed -i 's/\r$//' {} +; rm -f m/Makefile; cp "$D/Kbuild" m/
python3 "$D/port.py" m
km M="$W/m" KBUILD_MODPOST_WARN=1 modules > build.log 2>&1 || { grep -E 'error' build.log | head; exit 1; }
"$(command -v llvm-strip-$S || command -v llvm-strip)" -g -o "$C/mt5931.ko" m/mt5931.ko; cp "${FIRMWARE:-m/firmware_5931/WIFI_RAM_CODE}" "$C/WIFI_RAM_CODE"; ls -l "$C"
# 3. install
M=lib/modules/$V-aeon/updates; F=lib/firmware/mt5931
case "$TARGET" in
	"") echo "Ready: $C";;
	*@*) tar -C "$C" -cf - mt5931.ko WIFI_RAM_CODE | ssh "$TARGET" "set -e; mkdir -p /$M /$F /tmp/w; tar -C /tmp/w -xf -; mv /tmp/w/mt5931.ko /$M/; mv /tmp/w/WIFI_RAM_CODE /$F/; rmdir /tmp/w; depmod $V-aeon; sync; modprobe mt5931; echo installed";;
	*) [ -d "$TARGET/usr/lib/modules/$V-aeon" ] || { echo "$TARGET does not contain the tablet system"; exit 1; }
	   install -D -m644 "$C/mt5931.ko" "$TARGET/usr/$M/mt5931.ko"; install -D -m644 "$C/WIFI_RAM_CODE" "$TARGET/usr/$F/WIFI_RAM_CODE"; depmod -b "$TARGET/usr" $V-aeon 2>/dev/null || depmod -b "$TARGET" $V-aeon; sync; echo "installed: $TARGET";;
esac
