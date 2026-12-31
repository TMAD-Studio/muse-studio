#!/bin/bash
# All expressions from six angles, from the saved file in four processes (N=).  FILE=other.blend
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; mkdir -p renders/rig/faces; N=${N:-4}
for((i=0;i<N;i++)); do "$B" -b --factory-startup "${FILE:-cerberus.blend}" --python-exit-code 1 -P faces.py -- $i $N 2>&1 | grep -E 'Error|  File' & done; wait; "$PY" faces.py --sheet
