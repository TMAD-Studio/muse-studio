# Lids together with the gaze: does the iris ever show through?   blender -b FILE -P gaze.py -- <angle>; python gaze.py --sheet -> renders/rig/gaze.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); W=260; A=(0,-38,-90)
C=[(f'{b}_{i}',dict(Blink=b,look=l)) for b in(.25,.5,.75,1) for i,l in enumerate(((1,0),(-1,0),(0,1),(0,-1)))]+[('two',{'Blink':1,'Blink_left':1}),('happy',{'Happy_eyes':1,'Blink':1}),('wide',{'Wide_eyes':1,'Blink':1}),('halfhappy',{'Happy_eyes':.5,'look':(1,0)})]
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw
    S=Image.new('RGB',(W*10,W*6),(228,228,230)); d=ImageDraw.Draw(S)
    for i,(n,_) in enumerate(C):
        for j,a in enumerate(A):
            p=Image.open(f'{HERE}/renders/rig/faces/z_{n}_{a}.png').convert('RGBA'); x=(i%10)*W; y=(j+3*(i//10))*W; S.paste(p,(x,y),p); d.text((x+4,y+4),f'{n} {a}',(0,0,0))
    S.save(HERE+'/renders/rig/gaze.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); pose('sheet'); a=int(sys.argv[-1])
    for n,k in C: face(**k); aim(a,0,(0,-.35,8.62),.8,W,W); snap(f'{HERE}/renders/rig/faces/z_{n}_{a}.png')
