# Closed eye and open mouths large, between the drawn angles: blender -b FILE -P between.py -- <part 0..2> <tag>; python between.py --sheet <tag> <tag>... -> renders/rig/between.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); W=360; A=(-48,-51,-54,-57,-60,57)
C=[('shut',dict(Blink=1),(-.1,-.45,8.68),.42),('ah',dict(Mouth_A=1),(0,-.5,8.42),.42),('oh',dict(Mouth_O=1),(0,-.5,8.42),.42)]
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw
    ts=sys.argv[sys.argv.index('--sheet')+1:]; S=Image.new('RGB',(W*len(A),W*len(C)*len(ts)),(228,228,230)); d=ImageDraw.Draw(S)
    for i,(n,*_) in enumerate(C):
        for t,T in enumerate(ts):
            for j,a in enumerate(A): p=Image.open(f'{HERE}/renders/rig/faces/b_{T}_{n}_{a}.png').convert('RGBA'); y=(i*len(ts)+t)*W; S.paste(p,(j*W,y),p); d.text((j*W+4,y+4),f'{T} {n} {a}',(0,0,0),font_size=18)
    S.save(HERE+'/renders/rig/between.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); q,T=int(sys.argv[-2]),sys.argv[-1]
    for n,k,c,w in C:
        face(**k)
        for j,a in enumerate(A):
            if j%3==q: aim(a,0,(-c[0] if a>0 else c[0],*c[1:]),w,W,W); snap(f'{HERE}/renders/rig/faces/b_{T}_{n}_{a}.png')
