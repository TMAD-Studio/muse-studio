# The wrist plate with the wrist straight and bent about 30 degrees: blender -b FILE -P wrist.py -- <0|1>; python wrist.py --sheet -> renders/rig/wrist.png
import os,sys; HERE=os.path.dirname(os.path.abspath(__file__)); mode=sys.argv[-1]
C=[('sheet',None),('straight',(.5,-.15,.85)),('thumbside',(.85,-.15,.5)),('littleside',(.1,-.05,1)),('palmwards',(.5,-.7,.6)),('backwards',(.5,.45,.75))]
if mode=='--sheet':
    from PIL import Image,ImageDraw
    S=Image.new('RGB',(400*len(C),1200),(228,228,230)); d=ImageDraw.Draw(S)
    for i,(n,_) in enumerate(C):
        for j,v in enumerate(('palm','edge','back')): p=Image.open(f'{HERE}/renders/rig/faces/w_{n}_{v}.png').convert('RGBA'); S.paste(p,(i*400,j*400),p); d.text((i*400+6,j*400+4),n+' '+v,(0,0,0))
    S.save(HERE+'/renders/rig/wrist.png'); sys.exit()
exec(open(HERE+'/posing.py',encoding='utf8').read())
for i,(n,h) in enumerate(C):
    if i%2!=int(mode): continue
    stand()
    if h: limb('L',(.9,-.1,-.45),(.5,-.15,.85),(.5,-.15,.85)); palm('L',(0,-1,0)); limb('L',None,None,h)
    d=palm_dir('L'); a=math.degrees(math.atan2(d.x,-d.y)); c=tuple(PB['DEF-hand.L'].head.lerp(PB['DEF-hand.L'].tail,.7))
    for k,v in((0,'palm'),(90,'edge'),(180,'back')): aim(a+k,0,c,1.3,400,400); snap(f'{HERE}/renders/rig/faces/w_{n}_{v}.png')
