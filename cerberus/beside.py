# The drawings beside the model, whole figure: front, three-quarter (turntable frame), side, back -> renders/beside.png
from PIL import Image,ImageChops
def cut(p,ref):
    i=Image.open(p).convert('RGBA')
    if ref: j=i.convert('RGB'); b=ImageChops.difference(j,Image.new('RGB',j.size,j.getpixel((3,3)))).convert('L').point(lambda a:255*(a>40)).getbbox(); i=j
    else: b=i.getchannel('A').point(lambda a:255*(a>8)).getbbox(); c=Image.new('RGBA',i.size,(232,232,232,255)); c.alpha_composite(i); i=c.convert('RGB')
    i=i.crop((max(b[0]-8,0),max(b[1]-4,0),min(b[2]+8,i.width),min(b[3]+4,i.height))); return i.resize((round(1100*i.width/i.height),1100),3)
def fixed(v,model):                                                       # drawing and model at one scale, not each fitted to its own box
    C=dict(front=247,side=255,back=254)[v]; w=dict(front=230,side=170,back=230)[v]
    if not model: i=Image.open(f'references/{v}-view.png').convert('RGB'); b=(C-w,5,C+w,1020)
    else: i=Image.open(f'renders/build/{v}.png').convert('RGBA'); s=i.width/512; c=Image.new('RGBA',i.size,(232,232,232,255)); c.alpha_composite(i); i=c.convert('RGB'); b=(i.width/2-w*s,(5-1005+493)*s+i.height/2,i.width/2+w*s,(1020-1005+493)*s+i.height/2)
    return i.crop(tuple(map(int,b))).resize((round(1100*2*w/1015),1100),3)
g=[]
for r,m in(('references/front-view.png','front'),('renders/turn/q.png','three'),('references/side-view.png','side'),('references/back-view.png','back')): g+=[(cut(r,1),2),(cut(f'renders/build/{m}.png',0),16)] if m=='three' else [(fixed(m,0),2),(fixed(m,1),16)]
W=Image.new('RGB',(sum(i.width+s for i,s in g),1100),'white'); x=0
for i,s in g: W.paste(i,(x,0)); x+=i.width+s
W.save('renders/beside.png'); print(W.size)
