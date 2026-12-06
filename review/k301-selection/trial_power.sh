#!/usr/bin/env bash
# Quarantine only: known TE native project, local films and inspection-only outputs. No process overrides.
set -eu -o pipefail
cd "$(dirname "$0")/../.."
Q=$(realpath "${1:?TE private trial directory}"); W=$(realpath -m "${2:?new private work directory}")
B="$Q/trial/hardware/size25-six/tidyboard.kicad_pcb"; test ! -e "$W"; umask 077; mkdir -p "$W/tmp"
export FEM_SNAP_MM=.0001 FEM_BARREL_MM=.018 OPENBLAS_NUM_THREADS=1 TMPDIR="$W/tmp" PYTHONDONTWRITEBYTECODE=1
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONPATH="${PYTHONPATH:-}:$PWD/hardware/tidyboard/tools:$PWD/manufacturing/size25:$PWD/hardware/guard/tools"
python3 -B review/k301-relay/check.py "$Q" >"$W/bound-trial.json"
for model in shared_ground joined_power; do
    script=manufacturing/size25/power/shared_ground.py; meshes=(.15 .075)
    if [[ $model == joined_power ]]; then script=review/k301-selection/trial_power.py; meshes=(.30 .15); fi
    python3 -B "$script" export "$B" "$W/$model.json.gz"
    for mesh in "${meshes[@]}"; do
        env -u LD_LIBRARY_PATH PYTHONPATH="$PWD/hardware/tidyboard/tools:$PWD/hardware/guard/tools" "$FEM_PYTHON" -B "$script" solve "$W/$model.json.gz" "$W/$model-$mesh.json" "$mesh"
    done
done
# result.py writes the complete receipt BEFORE using the host margin as its exit status.
# A physical margin regression must remain visible; never assert that the trial is eligible.
python3 -B manufacturing/size25/power/result.py "$B" "$W"
