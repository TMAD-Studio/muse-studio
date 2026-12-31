#!/bin/bash
# ./restart.sh [FILE]
cd "$(dirname "$0")"; . ../paths.sh; export F="${1:-cerberus.blend}" B="$BLENDER"; one(){ "$B" -b --factory-startup "$F" --python-exit-code 1 -P restart.py -- $1 2>&1 | grep -E '^RESTART|Error|  File'; }; export -f one
printf '%s\n' undisturbed softness smile swing_off_on jump_ahead jump_back posed refresh | xargs -P 4 -I{} bash -c 'one {}' | sort
