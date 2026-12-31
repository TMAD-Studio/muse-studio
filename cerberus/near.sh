#!/bin/bash
# Close views between the drawn angles and at the joints in the poses, three processes, nothing saved -> renders/near_quarter.png, near_pose.png. ./near.sh [regions]
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; P="$PY"
for f in outfit trim build; do "$PY" -c "import sys;compile(open(sys.argv[1],encoding='utf8').read(),sys.argv[1],'exec')" $f.py || exit 1; done   # a slip shows at once, not after a build
rm -f renders/near_*.png
r(){ local o; o=$(BALD=1 BLOCK=no "$B" -b --factory-startup --python-exit-code 1 -P build.py -- "$@" 2>&1); local e=$?; echo "$o" | grep -E 'Error|error|  File|OBJECTS' | grep -v Saved | tail -6; return $e; }
q(){ for i in $1; do for k in 1 2 3 4; do echo -n "${i}_q$k "; done; done; }
X="sit_hem sit_hips sit_knee sit_back step_hips"; Y="step_hips2 step_knee raise_arm raise_arm2"
r $(q "arm top") $(q hips) & a=$!; r $(q "legs feet") & b=$!; r $X $Y & c=$!; bad=0; for i in $a $b $c; do wait $i || bad=1; done; [ $bad = 1 ] && { echo BUILD FAILED; exit 1; }
"$P" grid.py near_a.png 800 "$(q arm)" "$(q top)" & "$P" grid.py near_b.png 800 "$(q hips)" "$(q feet)" & "$P" grid.py near_c.png 1100 "$(q legs)" & "$P" grid.py near_pose.png 700 "$X" "$Y" & wait
