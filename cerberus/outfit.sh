#!/bin/bash
# Regions of the outfit without hair, nothing saved: ./outfit.sh "arm top" [extra views]   -> renders/outfit_<region>.png, drawing beside model. One Blender builds her once and takes all the pictures.
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; R=$1; shift
for f in outfit trim build; do "$PY" -c "import sys;compile(open(sys.argv[1],encoding='utf8').read(),sys.argv[1],'exec')" $f.py || exit 1; done   # a slip shows at once, not after a build
V="$*"; for i in $R; do rm -f renders/outfit_$i.png renders/build/${i}_{front,side,back}.png; V="$V ${i}_front ${i}_side ${i}_back"; done
BALD=1 BLOCK=no "$B" -b --factory-startup --python-exit-code 1 -P build.py -- $V 2>&1 | grep -E 'Error|error|  File|OBJECTS|assert|TIME' | grep -v Saved | tail -8
for r in $R; do "$PY" outfit_sheet.py $r & done; wait
