#!/bin/bash
# Every check of the face on the saved file, four at a time (N=; with seven running it was stopped once for low memory; about 7 minutes): the approved pictures, the drivers, all sheets in renders/rig, then the numbers alone (the speed is only true with nothing else running).
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; P="$PY"; export F="${FILE:-cerberus.blend}" B
one(){ "$B" -b --factory-startup "$F" --python-exit-code 1 -P $1 -- "${@:2}" 2>&1 | grep -E '^TURNED|^BLINK|Error|  File'; }; export -f one
printf '%s\n' "turned.py" "pixels.py new" "gaze.py 0" "gaze.py -38" "gaze.py -90" "strip.py 0" "strip.py 1" "strip.py 2" "four.py 0 new" "four.py 1 new" "four.py 2 new" "four.py 3 new" "between.py 0 new" "between.py 1 new" "between.py 2 new" "faces.py 0 3" "faces.py 1 3" "faces.py 2 3" "combos.py 0" "combos.py 1" "combos.py 2" "combos.py 3" "combos.py 4" "combos.py 5" "combos.py 6" "combos.py 7" "nose.py" | xargs -P ${N:-4} -I{} bash -c 'one {}'
"$P" pixels.py --compare old new; for s in "gaze.py --sheet" "strip.py --sheet" "four.py --sheet new" "between.py --sheet new" "faces.py --sheet" "combos.py --sheet" "nose.py --sheet"; do "$P" $s; done; one blink.py
