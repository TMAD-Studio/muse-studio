# The nose with an open mouth between the drawn angles, large: blender -b FILE -P nose.py; python nose.py --sheet -> renders/rig/nose.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); A=(-54,-60,-63,-66,60,63,66,75); C=(('shut',{}),('grin',dict(Grin=1)),('ah',dict(Mouth_A=1)),('oh',dict(Mouth_O=1)))
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw
    S=Image.new('RGB',(8*260,4*260),(228,)*3); d=ImageDraw.Draw(S)
    for j,(n,_) in enumerate(C):
        for i,a in enumerate(A): p=Image.open(f'{HERE}/renders/rig/faces/n_{n}{a}.png').convert('RGBA'); S.paste(p,(i*260,j*260),p); d.text((i*260+4,j*260+4),f'{n} {a}',(0,0,0),font_size=16)
    S.save(HERE+'/renders/rig/nose.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet')
    for n,k in C:
        face(**k)
        for a in A: aim(a,0,(0,-.5,8.52),.5,260,260); snap(f'{HERE}/renders/rig/faces/n_{n}{a}.png')
