#!/usr/bin/env bash
# Full source-to-fan checkpoint reproduction; after this run replay.sh to regenerate final native bytes from frozen ordinary proposal.
set -euo pipefail
source exploration/eight-core/env.sh
export CORE_TRIAL=core-work-rebuild TMPDIR=$PWD/.git/core-work-rebuild;[[ ! -e $TMPDIR ]];mkdir -p "$TMPDIR";D=$PWD/exploration/eight-core;python3 "$D/build.py" 82 86;python3 "$D/cleanup.py";B=$TMPDIR/project/tidyboard.kicad_pcb;cmp "$B" <(gzip -dc "$D/checkpoints/unverified-499-missing.kicad_pcb.gz");python3 "$D/fan.py" --locked;python3 "$D/cleanup.py";cmp "$B" <(gzip -dc "$D/checkpoints/unverified-433-missing.kicad_pcb.gz");sha256sum "$B"
