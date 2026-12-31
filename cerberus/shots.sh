#!/bin/bash
# Everything to judge the head by: all views in three processes (the first saves the file), then the sheets and protect.sh (fails if an approved part changed). About 40 s.
cd "$(dirname "$0")"; . ../paths.sh; P="$PY"
SAVE=${SAVE:-save} V1="h_front h_q_right front t12 t25 l72 l55 three raise" V2="h_right h_back c_q side t50 t62 sit step" V3="h_left h_q_left c_front c_right c_ql back t75 l20 tail_3" ./build.sh
"$P" angle_sheet.py & "$P" contact.py head_poses.png 4 900 three raise sit step & "$P" look.py & ./protect.sh "$(here)/cerberus-still.blend"; bad=$?; wait; exit $bad
