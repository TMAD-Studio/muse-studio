#!/bin/bash
# ./shoot.sh name ...: pictures from the rigged file in three processes, then one sheet of them -> renders/rig/sheet.png.   FILE=other.blend  SHEET=name  COLS=4
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; V=($(printf '%s\n' "$@" | sort)); n=$(( (${#V[@]}+2)/3 )); mkdir -p renders/rig
for((i=0;i<${#V[@]};i+=n)); do "$B" -b --factory-startup "${FILE:-cerberus.blend}" --python-exit-code 1 -P shots.py -- "${V[@]:i:n}" 2>&1 | grep -E 'Error|  File' & done; wait
"$PY" - "${SHEET:-sheet}" "${COLS:-4}" "$@" <<'P'
import sys; from PIL import Image,ImageDraw,ImageFont
s,c,*v=sys.argv[1:]; c=int(c); I=[Image.open(f'renders/rig/{n}.png').convert('RGBA') for n in v]; W=520; I=[i.resize((W,round(i.height*W/i.width))) for i in I]; h=max(i.height for i in I); r=(len(I)+c-1)//c; S=Image.new('RGB',(W*min(c,len(I)),h*r),(225,225,228)); d=ImageDraw.Draw(S); f=ImageFont.truetype('arial.ttf',22)
for k,i in enumerate(I): x,y=k%c*W,k//c*h; S.paste(i,(x,y),i); d.text((x+8,y+6),v[k],(30,30,30),f)
S.save(f'renders/rig/{s}.png'); print(f'renders/rig/{s}.png',S.size)
P
