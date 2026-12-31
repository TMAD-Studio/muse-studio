#!/bin/bash
# Only the face from four sides, close up, then the sheets for measuring (eye_grid.py). Nothing saved. Leaves the tails out.
cd "$(dirname "$0")"; . ../paths.sh; FACE=1 SAVE=no V1="c_front c_ql" V2="c_q" V3="c_right" ./build.sh; "$PY" eye_grid.py
