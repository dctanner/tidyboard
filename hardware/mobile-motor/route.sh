#!/bin/sh
set -eu
cd "$(dirname "$0")"
: "${FREEROUTING_CLI:=$HOME/.local/opt/freerouting-cli-2.6.0/freerouting-cli}"
mkdir -p .work/tmp
/usr/bin/python3 macro.py capture
/usr/bin/python3 macro.py place
W="$(realpath .work)"
bwrap --unshare-all --die-with-parent --clearenv --setenv HOME /tmp --setenv LANG C.UTF-8 --setenv PATH /usr/bin:/bin --ro-bind /usr /usr --symlink usr/lib /lib --symlink usr/lib64 /lib64 --ro-bind "$FREEROUTING_CLI" /router --bind "$W" /work --bind "$W/tmp" /tmp --dev /dev --proc /proc --chdir /work /router -de /work/motor.dsn -do /work/motor.ses -mp 35 -mt 1 --usage_and_diagnostic_data.disable_analytics=true --router.optimizer.enabled=false --router.fanout.enabled=false > .work/router.log 2>&1
/usr/bin/python3 macro.py finish
