# The test film (film.py): blender -b FILE -P clip.py -- make <film.blend>, then blender -b film.blend -P clip.py -- <part> <parts> <first> <every>; through ./clip.sh -> renders/swing.mp4 (front and side). Changes nothing in FILE.
# The swing is stored first: a render works it out from the last picture RENDERED, so unstored stills with gaps between them show a wrong swing.
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); a=sys.argv[sys.argv.index('--')+1:]
for f in('posing','film'): exec(open(f'{HERE}/{f}.py',encoding='utf8').read())
if a[0]=='make': film(); store_swing(); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[1]),copy=True)
else:
    i,n,first,every=map(int,a); todo=[(f,v) for f in range(first,END+1,every) for v in(0,1)][i::n]; PB['head']['Outlines while posing']=0.
    for f,v in todo: sc.frame_set(f); aim((-22,-90)[v],3,(0,(0,.45)[v],5.35),(7.35,6.42)[v],(630,550)[v],960); snap(f'{HERE}/renders/rig/clip/{"fs"[v]}{f:03d}.png')
