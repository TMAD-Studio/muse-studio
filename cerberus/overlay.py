# Model over drawing at one scale (100 px = 1 unit, soles row 1005). python overlay.py out.png scale view:x0,y0,x1,y1 ... : drawing, drawing with the model's outline in cyan, model
import sys,numpy as np; from PIL import Image,ImageDraw,ImageFilter
C=dict(front=247,side=255,back=254); o,k,*R=sys.argv[1:]; k=float(k); g=[]
for r in R:
    v,b=r.split(':'); x0,y0,x1,y1=map(int,b.split(',')); d=Image.open(f'references/{v}-view.png').convert('RGB'); m=Image.open(f'renders/build/{v}.png').convert('RGBA'); s=m.width/512
    box=((x0-C[v])*s+m.width/2,(y0-1005+493)*s+m.height/2,(x1-C[v])*s+m.width/2,(y1-1005+493)*s+m.height/2); z=(int((x1-x0)*k),int((y1-y0)*k))
    D=d.crop((x0,y0,x1,y1)).resize(z,3); B=Image.new('RGBA',m.size,(232,232,232,255)); B.alpha_composite(m); M=B.convert('RGB').crop(tuple(map(int,box))).resize(z,3)
    L=M.convert('L').filter(ImageFilter.FIND_EDGES).point(lambda a:255 if a>70 else 0); O=Image.composite(Image.new('RGB',z,(0,200,255)),Image.blend(D,Image.new('RGB',z,'white'),.25),L)
    for i in(D,O,M):
        q=ImageDraw.Draw(i)
        for y in range(-(-y0//50)*50,y1,50): q.line([(0,(y-y0)*k),(z[0],(y-y0)*k)],(255,0,255)); q.text((1,(y-y0)*k),str(y),(0,0,255))
        g.append(i)
W=Image.new('RGB',(sum(i.width+4 for i in g),max(i.height for i in g)),'white'); x=0
for i in g: W.paste(i,(x,0)); x+=i.width+4
W.save('renders/'+o); print(W.size)
