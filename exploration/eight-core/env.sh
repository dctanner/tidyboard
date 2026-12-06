source "$HOME/.local/share/seeed-kicad-mcp/env.sh"
export PYTHONPATH="$PYTHONPATH:${CAD_SITE:-$HOME/.cache/cad/base/064545004c6fa40f/lib/python3.14/site-packages}:${CAM_SITE:-$HOME/.cache/uv/archive-v0/rqckZUsgivgPX9ah/lib/python3.14/site-packages}:$PWD/hardware/tidyboard/tools"
export TMPDIR="$PWD/.git/core-work"; mkdir -p "$TMPDIR"
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export KICAD_CONFIG_HOME="$TMPDIR/cfg"
