# Expressions on top of each other, large: blender -b FILE -P combos.py -- <part 0..7>; python combos.py --sheet -> renders/rig/combos.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); W=320; M=(-48,-51,-54,-57,-60,57); N=(0,-38,-54,-90,38,57)
C=[('half left',dict(Blink=.5,look=(1,0)),M),('half right',dict(Blink=.5,look=(-1,0)),M),('up',dict(Brows_up=1),N),('angry',dict(Brows_angry=1),N),('shut angry',dict(Blink=1,Brows_angry=1),N),('shut sad',dict(Blink=1,Brows_sad=1),N),('shut up',dict(Blink=1,Brows_up=1),N),('brows down',dict(Brows_down=1),(-48,-51,-57,-90,0,57))]
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw
    S=Image.new('RGB',(W*6,W*len(C)),(228,228,230)); d=ImageDraw.Draw(S)
    for i,(n,_,A) in enumerate(C):
        for j,a in enumerate(A): p=Image.open(f'{HERE}/renders/rig/faces/c_{n}_{a}.png').convert('RGBA'); S.paste(p,(j*W,i*W),p); d.text((j*W+4,i*W+4),f'{n} {a}',(0,0,0),font_size=18)
    S.save(HERE+'/renders/rig/combos.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); n,k,A=C[int(sys.argv[-1])]; face(**k)
    for a in A: aim(a,0,(-.08 if a<0 else .08 if a else 0,-.45,8.74),.5 if a else .72,W,W); snap(f'{HERE}/renders/rig/faces/c_{n}_{a}.png')
