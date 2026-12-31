#!/bin/bash
# ./softfilm.sh [FILE]: the landing close up, firm (left) and soft (right), front and side -> renders/soft.mp4 (half speed) and renders/rig/soft.png
cd "$(dirname "$0")"; . ../paths.sh; W=renders/rig/soft; mkdir -p $W; rm -f $W/*.png
for i in 0 1 2 3; do "$BLENDER" -b --factory-startup "${1:-cerberus.blend}" --python-exit-code 1 -P softfilm.py -- $i 2>&1 | grep -E 'Error|  File' & done; wait
"$PY" - <<'P'
from PIL import Image,ImageDraw
W='renders/rig/soft/'; o=lambda n:Image.open(W+n+'.png').convert('RGBA'); S=Image.new('RGB',(6*480,4*480),(228,228,230)); c=0
for k,f in enumerate(range(96,134)):
    b=Image.new('RGB',(1920,520),(228,228,230)); d=ImageDraw.Draw(b)
    for x,(v,s) in enumerate((v,s) for v in'fs' for s in'01'): a=o(f'{v}{s}_{f:03d}'); b.paste(a,(x*480,40),a); d.text((x*480+200,14),('firm','soft')[int(s)],(0,0,0),font_size=20)
    b.save(W+f'p{k:03d}.png')
    if f in(111,113,114,115,116,117,118,119,120,121,122,124): t=Image.blend(o(f'f0_{f:03d}').convert('RGB'),o(f'f1_{f:03d}').convert('RGB'),.0); a=o(f'f1_{f:03d}'); S.paste(a,(c%6*480,c//6*960),a); a=o(f's1_{f:03d}'); S.paste(a,(c%6*480,c//6*960+480),a); ImageDraw.Draw(S).text((c%6*480+6,c//6*960+6),str(f),(0,0,0),font_size=24); c+=1
S.save('renders/rig/soft.png')
P
ffmpeg -y -loglevel error -framerate 12 -i $W/p%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 renders/soft.mp4 && ls -la renders/soft.mp4
