# Both hands from the palm and the back: blender -b FILE -P hands.py -- <L|R>; python hands.py --sheet -> renders/rig/hands.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); W=380; N=['as built','open','straight','half','fist','point','spread']; O=HERE+'/renders/rig/faces/h_'
if '--sheet' in sys.argv:
    from PIL import Image,ImageDraw,ImageFont
    S=Image.new('RGB',(W*len(N),W*4),(228,228,230)); d=ImageDraw.Draw(S); f=ImageFont.truetype('arial.ttf',20)
    for i,n in enumerate(N):
        for j,(L,s) in enumerate((L,s) for L in'LR' for s in('palm','back')): p=Image.open(f'{O}{L}_{n}_{s}.png').convert('RGBA'); S.paste(p,(i*W,j*W),p); d.text((i*W+6,j*W+4),f'{n}, {L} {s}',(0,0,0),f)
    S.save(HERE+'/renders/rig/hands.png')
else:
    exec(open(HERE+'/posing.py',encoding='utf8').read()); L=sys.argv[-1]; s=1 if L=='L' else -1
    for n in N:
        stand(); limb(L,(s*.9,-.1,-.45),(s*.5,-.15,.85),(s*.1,-.05,1)); palm(L,(0,-1,0))
        if n=='open': curl(L,-.15)
        if n=='straight': curl(L,-.35)
        if n=='half': curl(L,.5)
        if n=='fist': curl(L,1)
        if n=='point': curl(L,1,('middle','ring','little','thumb')); curl(L,-.25,('index',))
        if n=='spread': curl(L,-.2); splay(L,16); splay(L,12,'little','ring')
        q=PB['DEF-hand.'+L]; c=tuple(q.tail)
        for a,v in((0,'palm'),(180,'back')): aim(a,0,c,1.7,W,W); snap(f'{O}{L}_{n}_{v}.png')
