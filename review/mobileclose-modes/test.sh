#!/bin/bash
set -euo pipefail
D=$(cd "$(dirname "$0")" && pwd);W=$(realpath -m "${1:?new disk-backed scratch}");test ! -e "$W";mkdir -p "$W";export TMPDIR=$W PYTHONDONTWRITEBYTECODE=1
for n in test test_bus;do cc -std=c11 -Wall -Wextra -Werror -fsanitize=undefined "$D/fw/$n.c" -o "$W/$n";"$W/$n";done
avr-gcc --version|head -1;avr-gcc -mmcu=atmega328p -Os -std=c11 -Wall -Wextra -Werror "$D/fw/main.c" -o "$W/inspection-only.elf";avr-size "$W/inspection-only.elf";python3 -B "$D/windows.py" > "$W/windows.json";cmp "$D/evidence/windows.json" "$W/windows.json";python3 -B "$D/timing.py" > "$W/timing.json";cmp "$D/evidence/timing.json" "$W/timing.json";echo 'pass: TWBR/max-age, full 5ms + watchdog/tail lookahead, all-sign intersample inequalities, hotplug negative control, pulse and spacing phase reserve'
if [[ ${2:-} == --release ]];then echo 'REFUSED: exact-edge and dynamic bounds, absence of end-to-end loaded hardware/park/brake/thermal/fault evidence. No operation.' >&2;exit 3;fi
