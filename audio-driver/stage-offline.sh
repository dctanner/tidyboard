#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-2.0-only
# Create ONLY a new private image-root fragment. Never modify an existing root.
set -euo pipefail
D=$(cd -- "$(dirname -- "$0")" && pwd -P)
V=$(realpath "${1:?pinned vendor modules/6.12.25-v8-16k+ directory}")
KO=$(realpath "${2:?built replacement .ko}")
TMPDIR=$(realpath "${TMPDIR:?private disk-backed scratch directory}"); export TMPDIR
case "$TMPDIR/" in /tmp/*|"${D%/*}/"*) exit 2;; esac
case "$(stat -f -c %T "$TMPDIR")" in tmpfs|ramfs) exit 2;; esac
R=$(mktemp -d "$TMPDIR/tidy-image.XXXXXXXX"); REL=6.12.25-v8-16k+
M=snd-soc-googlevoicehat-codec; P=kernel/sound/soc/bcm/$M.ko.xz
L="$R/lib/modules/$REL"; mkdir -p "$L"
# The Raspberry Pi firmware Git tree is a flat file snapshot, not a live
# root with build, weak-updates, or /usr symlinks. Fail closed on those.
[[ -z $(find "$V" -type l -print -quit) && -f "$V/modules.builtin" ]]
[[ $(sha256sum "$V/$P" | cut -d' ' -f1) == 6ce13768586611a4e98e4d67e61523fcade6cf4c89174b16c74488420b15a7d6 ]]
[[ $(modinfo -F vermagic "$KO") == "$(modinfo -F vermagic "$V/$P")" ]]
[[ $(modinfo -F alias "$KO") == *tidyboard,ordered-voicehat* ]]
# No duplicate with a different compression, separator spelling or search priority.
[[ $(find "$V" -iname 'snd?soc?googlevoicehat?codec.ko*' -printf '%P\n') == "$P" ]]
! grep -E 'snd.soc.googlevoicehat.codec\.ko$' "$V/modules.builtin" || exit 2
cp -a --reflink=auto "$V/." "$L/"
xz --check=crc32 -c "$KO" > "$L/$P"
depmod -b "$R" "$REL"
[[ $(realpath "$(modinfo -b "$R" -k "$REL" -n "$M")") == "$L/$P" ]]
[[ $(xz -dc "$L/$P" | sha256sum) == "$(sha256sum < "$KO")" ]]
grep -F 'tidyboard,ordered-voicehat ' "$L/modules.alias"
if grep -Fq 'Cgoogle,voicehat ' "$L/modules.alias"; then echo 'unexpected stock codec alias' >&2; exit 2; fi
mkdir "$R/overlay-artifact"; dtc -@ -I dts -O dtb -o "$R/overlay-artifact/tidy-audio.dtbo" "$D/../review/audio-system/tidy-audio.dts"
printf 'OFFLINE staged root: %s (no boot files changed or activated)\n' "$R"
