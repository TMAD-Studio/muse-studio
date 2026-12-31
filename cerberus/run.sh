#!/bin/bash
# Builds the rough body in three processes at once (each renders some views; the first saves the file).
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"
f(){ grep -E 'Error|error|  File|OBJECTS|assert' | grep -v Saved | tail -6; }
BLOCK=save "$B" -b --factory-startup --python-exit-code 1 -P body.py -- front side back rest 2>&1 | f &
BLOCK=no "$B" -b --factory-startup --python-exit-code 1 -P body.py -- three three_back raise 2>&1 | f &
BLOCK=no "$B" -b --factory-startup --python-exit-code 1 -P body.py -- raise_back sit step 2>&1 | f & wait
echo "Pictures: renders/block/. With your own drawings in references/ (cut by measure.py), match.py compares the outlines."
