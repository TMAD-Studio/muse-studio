#!/bin/bash
# ./flaws.sh FILE tag: the small flaws large -> renders/rig/flaws_<tag>.png
cd "$(dirname "$0")"; . ../paths.sh; seq 0 7 | xargs -P 4 -I{} "$BLENDER" -b --factory-startup "$1" --python-exit-code 1 -P flaws.py -- {} $2 2>&1 | grep -E 'Error|  File'; "$PY" flaws.py --sheet $2
