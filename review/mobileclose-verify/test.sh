#!/bin/bash
# No flash or operational calibration. Use NEW disk scratch. Optional SIMAVR_USR points at a local simavr dev tree.
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd);W=$(realpath -m "${1:?new work dir}");test ! -e "$W";mkdir -p "$W";export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
for n in test test_plant test_epoch test_codec test_dose;do cc -O2 -Wall -Wextra -Werror -std=c11 -fsanitize=undefined "$D/fw/$n.c" -lm -o "$W/$n";"$W/$n";done
avr-gcc --version|head -1;avr-gcc -mmcu=atmega328p -Os -Wall -Wextra -Werror -std=c11 "$D/fw/main.c" -o "$W/inspection-only.elf";avr-size "$W/inspection-only.elf"
if [[ -n ${SIMAVR_USR:-} ]];then S=$SIMAVR_USR;avr-gcc -mmcu=atmega328p -Os -Wall -Wextra -Werror -std=c11 "$D/fw/cycle_fixture.c" -o "$W/no-outputs-cycle-test.elf";cc -Wall -Werror -I"$S/include" -L"$S/lib/x86_64-linux-gnu" -Wl,-rpath,"$S/lib/x86_64-linux-gnu" "$D/simcycles.c" -lsimavr -o "$W/simcycles";"$W/simcycles" "$W/no-outputs-cycle-test.elf";fi
python3 "$D/plant.py" > "$W/plant.json";python3 "$D/analog.py" "$W/spice" > "$W/analog.json";echo 'PASS conditional continuous trajectory and ideal RC/gate transients; not powered tests.'
if [[ ${2:-} == --release ]];then echo 'REFUSED: no full guaranteed operating window, no authorized assembly/installed brake, pack or hot CM5 qualification.' >&2;exit 3;fi
