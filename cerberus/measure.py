# Cuts the body sheet into three views of the same scale (512x1024, soles near row 1005) -> references/{front,side,back}-view.png, and enlarged grids of them.
import os; from PIL import Image,ImageDraw,ImageFont; import numpy as np
H=os.path.dirname(os.path.abspath(__file__)); s=Image.open(H+'/references/body-sheet.png').convert('RGB'); f=ImageFont.truetype('arial.ttf',15)
V={}
for n,(x,y,w,h) in dict(front=(0,0,512,1024),side=(512,7,493,986),back=(995,8,489,978)).items(): V[n]=s.crop((x,y,x+w,y+h)).resize((512,1024),Image.LANCZOS); V[n].save(f'{H}/references/{n}-view.png')
def grid(n,x0,y0,x1,y1,k,step=20):
    i=V[n].crop((x0,y0,x1,y1)).resize(((x1-x0)*k,(y1-y0)*k),Image.LANCZOS); d=ImageDraw.Draw(i)
    for x in range(-(-x0//step)*step,x1,step): d.line([((x-x0)*k,0),((x-x0)*k,i.height)],fill=(0,90,255) if x%100 else (255,0,200)); d.text(((x-x0)*k+2,1),str(x),fill=(0,0,160),font=f)
    for y in range(-(-y0//step)*step,y1,step): d.line([(0,(y-y0)*k),(i.width,(y-y0)*k)],fill=(0,90,255) if y%100 else (255,0,200)); d.text((1,(y-y0)*k+1),str(y),fill=(0,0,160),font=f)
    return i
def row(name,*g): W=Image.new('RGB',(sum(i.width for i in g)+10*len(g),max(i.height for i in g)),'white'); x=0
def sheet(name,g):
    W=Image.new('RGB',(sum(i.width+10 for i in g),max(i.height for i in g)),'white'); x=0
    for i in g: W.paste(i,(x,0)); x+=i.width+10
    W.save(f'{H}/renders/{name}.png'); print(name,W.size)
sheet('grid_top',[grid('front',70,0,430,430,3),grid('side',80,0,350,430,3),grid('back',70,0,440,430,3)])
sheet('grid_low',[grid('front',30,400,460,1024,2),grid('side',100,400,350,1024,2),grid('back',50,400,460,1024,2)])
for n,v in V.items():
    a=np.asarray(v).astype(int); m=(abs(a-a[6,6]).max(2)>32); print(n)
    for y in range(20,1010,30):
        r=np.flatnonzero(np.diff(np.r_[0,m[y].astype(int),0])); print(' ',y,[(int(p),int(q)) for p,q in zip(r[::2],r[1::2]) if q-p>3])
