#!/usr/bin/env bash
# Fetch only public DT / driver evidence, not a firmware installation. Local caches only.
set -eu
W=${1:?give absolute non-Git, disk-backed cache directory}
case "$(realpath -m "$W")/" in /tmp/*) echo 'refusing /tmp' >&2; exit 2;; esac
mkdir -p "$W"; cd "$W"; ! git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo 'outside Git only' >&2; exit 2; }
FW=676efed1194de38975889a34276091da1f5aadd3
SRC=3dd2c2c507c271d411fab2e82a2b3b7e0b6d3f16
fetch() { curl -fLsS --retry 2 "https://raw.githubusercontent.com/raspberrypi/$1/$2/$3" -o "${3##*/}"; }
fetch firmware "$FW" boot/bcm2712-rpi-cm5-cm5io.dtb
fetch firmware "$FW" extra/git_hash
fetch firmware "$FW" 'modules/6.12.25-v8-16k+/modules.dep'
[[ $(<git_hash) == "$SRC" ]]
for p in sound/soc/bcm/{Kconfig,Makefile,rpi-simple-soundcard.c,googlevoicehat-codec.c} sound/soc/dwc/dwc-i2s.c arch/arm/boot/dts/overlays/googlevoicehat-soundcard-overlay.dts arch/arm64/configs/bcm2712_defconfig drivers/pinctrl/pinctrl-rp1.c arch/arm64/boot/dts/broadcom/rp1.dtsi include/dt-bindings/mfd/rp1.h; do fetch linux "$SRC" "$p"; done
