#!/usr/bin/env bash
# Reapply the independent ordinary path proposal and power trunks to the hashed native fan checkpoint from exact95. No autorouter or network needed.
set -euo pipefail
source exploration/eight-core/env.sh
D=$PWD/exploration/eight-core;export TMPDIR=$(realpath -m "${1:?new private directory inside .git}");[[ $TMPDIR == "$PWD"/.git/* && ! -e $TMPDIR ]];mkdir -p "$TMPDIR";cp -a hardware/exact95 "$TMPDIR/project";for x in carrier outputs usb-argo guard battery servo;do ln -s "$PWD/hardware/$x" "$TMPDIR/$x";done
B=$TMPDIR/project/tidyboard.kicad_pcb;gzip -dc "$D/checkpoints/unverified-433-missing.kicad_pcb.gz" >"$B";[[ $(sha256sum "$B"|cut -c1-64) == 9457e5c1719c463e7bc2c99ccaa230fd1b4f4eea6853582b1dbb58b1ecec0940 ]];cp "$D/evidence/initial-layout.json" "$TMPDIR/layout.json";python3 "$D/ordinary.py" export;gzip -dc "$D/checkpoints/ordinary-40.ses.gz" >"$TMPDIR/router/out.ses";[[ $(sha256sum "$TMPDIR/router/out.ses"|cut -c1-64) == 3d851103cffd166fa68a8d2368c1716e89fcd6abd7d154378aa188cc864a3b0e ]];python3 "$D/ordinary.py" import;python3 "$D/trunks.py";python3 "$D/cleanup.py";python3 "$D/seal.py";cmp "$B" "$D/unverified/tidyboard.kicad_pcb";sha256sum "$B"
