#!/bin/bash
# The face at the turntable's angles, then renders/video_face.png. Nothing saved, tails left out.
cd "$(dirname "$0")"; . ../paths.sh; FACE=1 SAVE=no V1="v0 v11 v25 v33 v40 v46" V2="v54 v65 v80 w20 v50 v52" V3="w38 w48 w56 w78 w51" ./build.sh; "$PY" video_face.py
