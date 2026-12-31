#!/bin/bash
# ./clip.sh [FILE] [every]: the test film, front and side -> renders/swing.mp4 and renders/rig/clip.png (every 6th picture). every=3: a quick look
cd "$(dirname "$0")"; . ../paths.sh; B="$BLENDER"; e=${2:-1}; W=renders/rig/clip; mkdir -p $W; rm -f $W/*; "$B" -b --factory-startup "${1:-cerberus.blend}" --python-exit-code 1 -P clip.py -- make $W/film.blend 2>&1 | grep -E 'Error|  File'
for i in 0 1 2 3; do "$B" -b --factory-startup $W/film.blend --python-exit-code 1 -P clip.py -- $i 4 1 $e 2>&1 | grep -E 'Error|  File' & done; wait
"$PY" - $e <<'P'
import glob,sys; from PIL import Image
e=int(sys.argv[1]); L=sorted(glob.glob('renders/rig/clip/f*.png')); O=[]
for k,f in enumerate(L):
    b=Image.new('RGB',(1180,960),(228,228,230))
    for x,g in((0,f),(630,f.replace('clip\\f','clip\\s').replace('clip/f','clip/s'))): a=Image.open(g).convert('RGBA'); b.paste(a,(x,0),a)
    b.save(f'renders/rig/clip/p{k+1:03d}.png'); O.append((int(f[-7:-4]),b))
from PIL import ImageDraw
P=O[::max(1,6//e)]; S=Image.new('RGB',(7*344,-(-len(P)//7)*280))
for k,(n,b) in enumerate(P): b=b.resize((344,280)); ImageDraw.Draw(b).text((4,4),str(n),(0,0,0)); S.paste(b,(k%7*344,k//7*280))
S.save('renders/rig/clip.png'); print(len(L),'pictures')
P
ffmpeg -y -loglevel error -framerate $((24/e)) -i $W/p%03d.png -c:v libx264 -pix_fmt yuv420p -crf 18 ${3:-renders/swing.mp4} && ls -la ${3:-renders/swing.mp4}
