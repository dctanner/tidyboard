#!/usr/bin/env bash
# Rebuild the two final candidates from their audited rectangular exchange.
# Each command changes subassemblies/real seam objects by identity; no staged
# snapshot is an input to any transformation. The nested original project is
# copied solely to resolve clearance, sheet and footprint-library settings.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"; L=$PWD/manufacturing/viable; W=$(realpath -m "${1:?NEW private disk-backed directory}"); [[ ! -e "$W" ]]; mkdir -p "$W/tmp"; export TMPDIR=$W/tmp PYTHONDONTWRITEBYTECODE=1; source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export PYTHONPATH="${CAM_PY_PATH:?Shapely 2.2 NumPy SciPy Gerbonara}:$PYTHONPATH"; [[ $(kicad-cli version) == 10.0.8 ]]; cp -a hardware "$W/"; H=$W/hardware/tidyboard; B=$H/tidyboard.kicad_pcb; cp "$L/seeds/exchange-rectangle.inspection-only.kicad_dru" "$H/tidyboard.kicad_dru"; gzip -dc "$L/seeds/exchange-rectangle.kicad_pcb.gz" >"$B"; ck(){ local real; real=$(sha256sum "$1"|cut -d' ' -f1); echo "$real $2"; [[ $real == "$2" ]]; }; ck "$B" 1953ef04a4a8c192fdec4caad4566a60d9bc74b371d0addc3c2715345c1f0c7c
# Keep project basename and matching adjacent rules at every refill.
step(){ local label=$1 expected=$2 tool=$3; shift 3; mkdir "$W/$label"; cp "$H/tidyboard.kicad_"{pro,dru} "$W/$label/"; local N="$W/$label/tidyboard.kicad_pcb"; case "$tool" in
 local) python3 "$L/local.py" "$B" "$N" "$1" "$W/$label/log.json";;
 control) python3 "$L/control.py" "$B" "$N" "$1" "$W/$label/log.json";;
 packcell) python3 "$L/packcell.py" "$B" "$N" "$1" "$2" "$W/$label/log.json" --lower;;
 seams) python3 "$L/seams.py" "$B" "$N" "$W/$label/log.json" "$@";;
 profile) python3 "$L/profile.py" "$B" "$N" "$W/$label/log.json" "$@";; esac; ck "$N" "$expected"; B=$N; }
step pack 5a101e7984b8e78ded3e2b14971192b7bd9d80737cedf0e1faba98c1b7056173 local "$L/pack-config.json"
step arm 492efc4538b5b52eb3f89db869ca60923a7fa8d780d10c3398a8c7f7db8cbbdc control '{"SW900":[139,194,90,1],"TP907":[130,186,0],"J301":[176,195,0],"H1":[219,200,0],"arm_legend":[144.5,196.5]}'
step support 7247997c77ec556bfcf71eb9713cfaa7ac82e3e38cfd5243fdf3c03aca2645f6 control '{"H4":[135.5,76,0],"TP553":[153,75,0],"host_legend":[157.5,75]}'
step west-slice 5d2bb7337be98bb8cd71cb595fb085933b5b43e52f4c64b5dd3db6228895325b packcell -2 0
step reland c36751b644ceccf85f19dfbe0779f549e6e3fcbb38e793b2143f80410fb95377 seams 99a3a17a 94158df6 7ebaf15c 050d99c3 21076534
step corner 2751e08d3892b0ac3ca1e46bff43792720a1441cc1fbe5596f1d812e8a864679 control '{"H1":[217,200,0]}'
P=$B; step rectangle b9c2f31e0d702f28d38896af2d82d8c3157200ec1137d83994c6d5ae1b1c27ca profile rectangle 0 .25 0 2
B=$P; step retained f382c1782905cd6ce0ce8eb4a6917b054cbf7cebf17e3d420de90c9b90d86ba0 profile profile 1.7 .38 .20 1.1
cp "$B" "$H/tidyboard.kicad_pcb"; mkdir "$W/consolidated"; cp "$H/tidyboard.kicad_"{pro,dru} "$W/consolidated/"; python3 "$L/lips.py" "$P" "$W/retained/log.json" "$W/consolidated/tidyboard.kicad_pcb" "$W/consolidated/log.json" 22; ck "$W/consolidated/tidyboard.kicad_pcb" 4eaa86f5acf7bbaae7441f4e3d3ff9c74b69a4cdc0847be98721392e21430aa6; cp "$W/consolidated/tidyboard.kicad_pcb" "$H/tidyboard.kicad_pcb"; echo "Consolidated, inspection only: $H/tidyboard.kicad_pro"
