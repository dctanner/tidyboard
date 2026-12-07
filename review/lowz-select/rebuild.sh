#!/usr/bin/env bash
# From root. Rebuild frozen native delta from the two locally available commits, NOT their STEP or CAM. No network or checkout edits.
set -eu
umask 077; export W=$(realpath -m "${1:?new private rebuild directory}"); test ! -e "$W"; mkdir -p "$W/frozen" "$W/input";source review/compact-bias/env.sh
f=3eacc201d0e1be475ca59e1703d13f67c802a2f9;c=f08f31b6ccf7a49656cacc2894d79352e46941cb; git archive "$f" hardware/lowz-fets hardware/compact-bias review/lowz-fets/merge.py | tar -x -C "$W/frozen";git archive "$c" hardware/compact-bias review/lowz-caps/evidence/bom-per-ref.csv | tar -x -C "$W/input"; h="$W/input/hardware";cp "$W/input/review/lowz-caps/evidence/bom-per-ref.csv" "$h/compact-bias/";for l in carrier usb-argo outputs servo guard battery;do ln -s "$PWD/hardware/$l" "$h/$l";done
python3 "$W/frozen/review/lowz-fets/merge.py" "$h/compact-bias" "$h/lowz-select";python3 review/lowz-select/restore-fr.py "$h/lowz-select";for f in tidyboard.kicad_pcb battery.kicad_sch servo12.kicad_sch guard.kicad_sch;do cmp "$h/lowz-select/$f" "hardware/lowz-select/$f";done;echo 'Combined native PCB and changed sheets byte-identical; BOM is separately reconciled.'
