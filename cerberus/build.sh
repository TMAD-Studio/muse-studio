#!/bin/bash
# Builds the character and its pictures in three processes at once (the first saves the file), then the comparison sheets. BALD=1: face without hair, face views only.
cd "$(dirname "$0")"; . ../paths.sh; mkdir -p renders/build; B="$BLENDER"
f(){ grep -E 'Error|error|  File|OBJECTS|assert' | grep -v Saved | tail -8; }
r(){ BLOCK=$1 "$B" -b --factory-startup --python-exit-code 1 -P build.py -- ${@:2} 2>&1 | f; }
if [ "$BALD" = 1 ]; then r no c_front c_q & r no c_right c_ql & r no h_q_right h_right h_front & wait
else r ${SAVE:-save} ${V1:-h_front h_q_right h_right c_front} & r no ${V2:-h_back h_left h_q_left c_q c_right} & r no ${V3:-c_ql tail_f tail_s tail_b tail_3} & wait; fi
"$PY" head_sheet.py
