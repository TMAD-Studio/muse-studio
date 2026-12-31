# The three pictures of the rig for the user -> renders/rig_poses.png, rig_faces.png, rig_hands.png (after shoot.sh ready greet walk sit_all howl, faces.sh and hands.py L, R)
import os; from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__))+'/renders/'; h=1150; I=[]; BG=(230,230,232,255)
for n in('ready','greet','walk','sit_all','howl'): i=Image.open(f'{H}rig/{n}.png').convert('RGBA'); b=Image.new('RGBA',i.size,BG); b.alpha_composite(i); I.append(b.convert('RGB').resize((i.width*h//i.height,h)))
W=Image.new('RGB',(sum(i.width for i in I),h)); x=0
for i in I: W.paste(i,(x,0)); x+=i.width
W.save(H+'rig_poses.png')
f=ImageFont.truetype('arial.ttf',24); c=[(0,'Neutral'),(2,'Half closed'),(4,'Closed'),(5,'Wink and smile'),(6,'Happy, grin'),(7,'Surprised'),(8,'Angry'),(9,'Sad'),(12,'"ah"'),(13,'"ee"'),(16,'"oh"'),(17,'Looks to her left')]; q=300; S=Image.new('RGB',(q*3*4+30,(q+34)*3),BG[:3]); d=ImageDraw.Draw(S)
for k,(n,t) in enumerate(c):
    x,y=(k%4)*(q*3+10),(k//4)*(q+34); d.text((x+8,y+4),t,(30,30,30),f)
    for j,a in enumerate((0,-38,-90)): p=Image.open(f'{H}rig/faces/{n}_{a}.png').convert('RGBA').resize((q,q)); S.paste(p,(x+j*q,y+34),p)
S.save(H+'rig_faces.png')
N=[('straight','Open'),('spread','Spread'),('half','Half closed'),('fist','Fist'),('point','Pointing')]; w=360; S=Image.new('RGB',(w*10,w+40),BG[:3]); d=ImageDraw.Draw(S)
for i,(n,t) in enumerate(N):
    d.text((i*w*2+8,6),t,(30,30,30),f)
    for j,k in enumerate(('L_%s_palm','R_%s_back')): p=Image.open(f'{H}rig/faces/h_{k%n}.png').convert('RGBA').crop((60,75,330,345)).resize((w,w)); S.paste(p,((i*2+j)*w,40),p)
S.save(H+'rig_hands.png')
