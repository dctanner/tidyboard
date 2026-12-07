#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Recreate the pinned out-of-tree build in a NEW disk-backed work directory.
set -euo pipefail
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
I=$(realpath "${1:?directory with the four inputs in README.md}")
TMPDIR=$(realpath "${TMPDIR:?supply private disk-backed TMPDIR}"); export TMPDIR
case "$TMPDIR/" in /tmp/*|"${D%/*}/"*) exit 2;; esac
case "$(stat -f -c %T "$TMPDIR")" in tmpfs|ramfs) exit 2;; esac
B=$(mktemp -d "$TMPDIR/tidy-kbuild.XXXXXXXX"); cd "$B"
SRC=3dd2c2c507c271d411fab2e82a2b3b7e0b6d3f16
REL=6.12.25-v8-16k+
MOD=snd-soc-googlevoicehat-codec
(cd "$I" && sha256sum --quiet -c "$D/inputs.sha256")
tar -xf "$I/linux.tar.gz"; S="$B/linux-$SRC"; K="$B/headers"; M="$B/module"
mkdir "$K" "$M"; cp "$D"/{Makefile,tidy-codec.c,sdmode.h} "$M/"
xz -dc "$I/configs.ko.xz" > configs.ko
bash "$S/scripts/extract-ikconfig" configs.ko > vendor.config
cp vendor.config "$K/.config"
args=(ARCH=arm64 CROSS_COMPILE="${CROSS_COMPILE:-aarch64-linux-gnu-}" LOCALVERSION=+ RUSTC=no-rustc)
if [[ -n ${KBUILD_CC:-} ]]; then args+=("CC=$KBUILD_CC"); fi
make -s -C "$S" O="$K" "${args[@]}" olddefconfig
# Same 11.4.0 GCC, ld 2.38 and config; tolerate only packaging text drift.
diff -u <(grep -v '^CONFIG_CC_VERSION_TEXT=' vendor.config) <(grep -v '^CONFIG_CC_VERSION_TEXT=' "$K/.config")
make -s -C "$S" O="$K" "${args[@]}" -j4 modules_prepare
cp "$I/Module.symvers" "$K/Module.symvers" # modules_prepare alone has no vendor CRCs
[[ $(make -s -C "$K" "${args[@]}" kernelrelease) == "$REL" ]]
make -s -C "$K" M="$M" "${args[@]}" W=1 modules
[[ $(modinfo -F vermagic "$M/$MOD.ko") == "$(modinfo -F vermagic "$I/$MOD.ko.xz")" ]]
[[ $(modinfo -F alias "$M/$MOD.ko") == *tidyboard,ordered-voicehat* ]]
readelf -h "$M/$MOD.ko" | grep -q 'Machine:.*AArch64'
printf 'OFFLINE module: %s\n' "$M/$MOD.ko"; sha256sum "$M/$MOD.ko"
