# The four face fixes beside each other (gaze in a blink, brows, closed lid, chin): blender -b FILE -P four.py -- <part 0..3> <tag>; python four.py --sheet <tag> [<tag to put above it>] -> renders/rig/four_<tag>.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); W=300; A=(0,-38,38,-90); T=sys.argv[-1]
C=[('open',{}),('look0',dict(look=(1,0))),('look50',dict(look=(1,0),Blink=.5)),('look75',dict(look=(1,0),Blink=.75)),('happy50',dict(look=(1,0),Happy_eyes=.5)),('shut',dict(Blink=1)),('down',dict(Brows_down=1)),('ah',dict(Mouth_A=1)),('oh',dict(Mouth_O=1)),('grin',dict(Grin=1,Happy_eyes=1))]
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw
    S=Image.new('RGB',(W*len(C),W*4),(228,228,230)); d=ImageDraw.Draw(S)
    for i,(n,_) in enumerate(C):
        for j,a in enumerate(A): p=Image.open(f'{HERE}/renders/rig/faces/f_{T}_{n}_{a}.png').convert('RGBA'); S.paste(p,(i*W,j*W),p); d.text((i*W+4,j*W+4),f'{n} {a}',(0,0,0))
    S.save(f'{HERE}/renders/rig/four_{T}.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); a=A[int(sys.argv[-2])]
    for n,k in C:
        if T=='old' and n=='down': k={}
        face(**k); aim(a,0,(0,-.35,8.58),.85,W,W); snap(f'{HERE}/renders/rig/faces/f_{T}_{n}_{a}.png')
