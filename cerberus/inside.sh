#!/bin/bash
# Looks inside the SAVED model with the character-3d skill's tools, with the right face shape for each angle. Changes nothing. A few seconds.
#   ./inside.sh <layers|clay|line|projection|alpha> <head|body> <deg> [deg ...] [-- --only 'Ear*' --hide 'Side locks']      deg: + from her left, - from her right (sheet's 45 is 38)
# layers: every part in a colour of its own (which part is that?). clay: shape without colour. projection: the edges really in sight. -> renders/inside_<style>_<deg>.png
cd "$(dirname "$0")"; . ../paths.sh; H="$(here)"; S="$SKILL"; P="$PY"; B="$BLENDER"
st=$1; case $2 in head) box="0 -.17 8.9 2.4";; body) box="0 .3 4.9 11.2";; *) echo "head or body?"; exit 2;; esac; shift 2; A=(); while [ $# -gt 0 ] && [ "$1" != -- ]; do A+=("$1"); shift; done; [ "$1" = -- ] && shift
mkdir -p "$S/artifacts/.temp" "$S/artifacts/cerberus" renders/build
one(){ local d=$1 c=renders/build/at_$1_$$.blend l=t$$_${1//[.-]/m}; shift; local o; o=$("$B" -b --factory-startup --python-exit-code 1 cerberus.blend -P at_angle.py -- $d "$H/$c" 2>&1) || { echo "$o" | tail -4; rm -f $c; return 1; }
  o=$("$P" -X utf8 -B "$S/scripts/run.py" preview cerberus --blend "$H/$c" --style $st --shots yaw$d:1 --box $box --size ${SIZE:-1000} --label $l "$@" 2>&1) || { echo "$o" | tail -4; rm -f $c; return 1; }
  mv "$S"/artifacts/cerberus/*$l* renders/inside_${st}_$d.png && echo "renders/inside_${st}_$d.png"; rm -f $c; }
bad=0; for ((i=0;i<${#A[@]};i+=3)); do p=(); for d in "${A[@]:i:3}"; do one $d "$@" & p+=($!); done; for q in ${p[@]}; do wait $q || bad=1; done; done; exit $bad
