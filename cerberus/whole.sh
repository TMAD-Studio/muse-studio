#!/bin/bash
# The whole figure with hair: saves cerberus-still.blend (without the rig), all sides and poses in three processes, sheets renders/whole.png and renders/poses.png, then protect.sh. Stops if a build fails.
# The three processes together take up to 17 GB of memory. SLOW=1 ./whole.sh: one after another, 6 GB.
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; P="$PY"
for f in outfit trim build; do "$PY" -c "import sys;compile(open(sys.argv[1],encoding='utf8').read(),sys.argv[1],'exec')" $f.py || exit 1; done   # a slip shows at once, not after a build
mkdir -p renders/build; rm -f renders/whole.png renders/poses.png
r(){ local o; o=$(BLOCK=$1 "$B" -b --factory-startup --python-exit-code 1 -P build.py -- ${@:2} 2>&1); local e=$?; echo "$o" | grep -E 'Error|error|  File|OBJECTS|assert' | grep -v Saved | tail -8; return $e; }
w(){ [ -z "$SLOW" ] || wait $1; }; r save front three raise & a=$!; w $a; r no side three_back sit & b=$!; w $b; r no back step tail_3 & c=$!; w $c; bad=0
wait $a || { wait; echo BUILD FAILED; exit 1; }; ./protect.sh "$(here)/cerberus-still.blend" & g=$!; for i in $b $c; do wait $i || bad=1; done; [ $bad = 1 ] && { wait; echo BUILD FAILED; exit 1; }
"$P" row.py whole.png 1300 front three side three_back back & "$P" row.py poses.png 1100 raise sit step & wait $g; bad=$?; wait; exit $bad
