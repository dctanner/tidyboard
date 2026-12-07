# Source from repo root; all artifacts in a private disk scratch directory supplied as W.
source "$HOME/.local/share/seeed-kicad-mcp/env.sh"; export TB_KI
export PYTHONPATH="$PWD/hardware/tidyboard/tools:$PWD/manufacturing/size25:$PYTHONPATH:$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages:$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 FEM_SNAP_MM=.0001 FEM_BARREL_MM=.018
export FEM=${FEM_PYTHON:-$HOME/.cache/tidyboard-finish95-fteLjc/relief/.git/closure/fem-venv/bin/python} CAD=${CAD_PYTHON:-$HOME/.local/share/uv/tools/print-check-toolkit/bin/python}
export TMPDIR="$W/tmp" KICAD_CONFIG_HOME="$W/cfg" XDG_CACHE_HOME="$W/cache";mkdir -p "$TMPDIR" "$KICAD_CONFIG_HOME" "$XDG_CACHE_HOME"
