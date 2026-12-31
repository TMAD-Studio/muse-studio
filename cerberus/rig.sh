#!/bin/bash
# Puts the control rig on the approved model and checks that the still picture has not changed. (about a minute)      OUT=other.blend ./rig.sh: does not touch cerberus.blend
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; P="$PY"; export OUT="${OUT:-$(here)/cerberus.blend}"; mkdir -p renders/rig
f(){ grep -E 'Error|  File|RIG|assert' | grep -v 'Saved\|Not freed\|scripts disabled' | tail -12; }; S=approved/05-outfit.blend; N=renders/rig/still_05.npz
[ $N -nt $S ] && [ $N -nt still.py ] || "$B" -b --factory-startup $S --python-exit-code 1 -P still.py -- dump $N 2>&1 | f &
"$B" -b --factory-startup $S --python-exit-code 1 -P rig.py 2>&1 | f; r=${PIPESTATUS[0]}; wait; [ $r = 0 ] || exit 1
"$B" -b --factory-startup "$OUT" --python-exit-code 1 -P still.py -- dump renders/rig/still_new.npz 2>&1 | f; [ ${PIPESTATUS[0]} = 0 ] || exit 1; "$P" still.py $N renders/rig/still_new.npz
