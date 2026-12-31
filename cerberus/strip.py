# Expressions while her face changes shape, 44 to 66 degrees, both sides: blender -b FILE -P strip.py -- <part 0..2>; python strip.py --sheet -> renders/rig/strip.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); A=(44,48,51,54,57,60,63,66); E_=[('blink',dict(Blink=1)),('half',dict(Blink=.5)),('grin',dict(Grin=1,Brows_up=1)),('ah',dict(Mouth_A=1,look=(1,0))),('sad',dict(Brows_sad=1,Frown=1,look=(-1,0)))]; W=300
if '--sheet' in sys.argv:
    from PIL import Image
    S=Image.new('RGB',(W*8,W*10),(228,228,230))
    for i,(n,_) in enumerate(E_):
        for j,a in enumerate(A):
            for k,s in enumerate((-1,1)): p=Image.open(f'{HERE}/renders/rig/faces/s_{n}_{s*a}.png').convert('RGBA'); S.paste(p,(j*W,(2*i+k)*W),p)
    S.save(HERE+'/renders/rig/strip.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); q=int(sys.argv[-1])
    for i,(n,k) in enumerate(E_):
        face(**k)
        for j,a in enumerate(A):
            if j%3==q:
                for s in(-1,1): aim(s*a,0,(0,-.35,8.62),.85,W,W); snap(f'{HERE}/renders/rig/faces/s_{n}_{s*a}.png')
