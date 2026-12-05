#!/usr/bin/env bash
# This branch's supported reproducible ECO input is frozen joined, not the independent lane PCBs.
# Full seven-cell reconstruction of the input is retained at git show dbadf3a:hardware/tidyboard/tools/rebuild_joined.sh.
exec bash "$(dirname "$0")/replay_integrated.sh" "$@"
