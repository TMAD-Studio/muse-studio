# The small flaws, large: blender -b FILE -P flaws.py -- <group 0..7> <tag>; python flaws.py --sheet <tag> -> renders/rig/flaws_<tag>.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); W=380; D=HERE+'/renders/rig/faces/'
def pic(v):                                                                             # (name, pose, camera angle, height angle, bone the camera looks at or a point, width, face)
    return v
V=[[('up0','up',0,0,'DEF-upperarm.L',1.5,{}),('up-38','up',-38,0,'DEF-upperarm.R',1.5,{}),('up38','up',38,0,'DEF-upperarm.R',1.5,{}),('up180','up',180,0,'DEF-upperarm.L',1.5,{})],
[('howl0','howl',0,0,'DEF-upperarm.L',1.5,{}),('howl-38','howl',-38,0,'DEF-upperarm.R',1.5,{}),('howl0R','howl',0,0,'DEF-upperarm.R',1.5,{}),('howl180','howl',180,0,'DEF-upperarm.R',1.5,{})],
[('leaf0','sit',20,35,'leafL',1.1,{}),('leaf1','sit',55,15,'leafL',1.1,{}),('leaf2','sit',-10,60,'leafL',1.1,{}),('leaf3','step',30,10,'leafL',1.1,{})],
[(f'lips{n}{a}','sheet',a,0,(0,-.56,8.42),.30,{n:1}) for n,a in(('Mouth_A',-63),('Mouth_A',66),('Mouth_O',-63),('Grin',-66))],
[(f'fleck{b}{a}','sheet',a,0,(-.08 if a<0 else .08,-.45,8.74),.42,{'Blink':b}) for b,a in((.5,-59),(.5,59),(.25,-59),(.75,-58))],
[('brow0','sheet',0,0,(.17,-.45,8.95),.36,dict(Blink=1,Brows_up=1)),('brow0r','sheet',0,0,(-.17,-.45,8.95),.36,dict(Blink=1,Brows_up=1)),('brow1','sheet',0,0,(.17,-.45,8.95),.36,dict(Blink=1,Brows_sad=1)),('brow2','sheet',57,0,(.17,-.45,8.95),.36,dict(Blink=1,Brows_up=1))],
[(f'mid{a}{n}','sheet',a,0,(.12,-.45,8.95),.40,k) for a in(54,61) for n,k in(('sad',dict(Blink=1,Brows_sad=1)),('ang5',dict(Brows_angry=.5)))],
[(f'far{b}{a}','sheet',a,0,(-.08,-.45,8.74),.42,{'Blink':b}) for b,a in((.5,-56),(.5,-57),(1,-57),(.75,-58))]]
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw
    t=sys.argv[-1]; S=Image.new('RGB',(W*4,W*len(V)),(228,228,230)); d=ImageDraw.Draw(S)
    for i,g in enumerate(V):
        for j,v in enumerate(g): p=Image.open(f'{D}x_{t}_{v[0]}.png').convert('RGBA'); S.paste(p,(j*W,i*W),p); d.text((j*W+4,i*W+4),v[0],(0,0,0),font_size=18)
    S.save(f'{HERE}/renders/rig/flaws_{t}.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); g,t=int(sys.argv[-2]),sys.argv[-1]; last=None
    for n,p,a,e,c,w,k in V[g]:
        if p!=last: pose(p); last=p
        face(**k)
        if c=='leafL': c=PB['DEF-hips'].matrix@PB['DEF-hips'].bone.matrix_local.inverted()@Vector((.68,-.5,5.45))
        elif isinstance(c,str): c=PB[c].head.copy()
        aim(a,e,c,w,W,W); snap(f'{D}x_{t}_{n}.png')
