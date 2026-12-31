# Enlarged drawing with a px grid (the px of references/{front,side,back}-view.png), to trace ornament from. python trace.py out.png scale view:x0,y0,x1,y1 ...   view "big" = front.png (cleaner) laid on the front-view px
import sys; from PIL import Image,ImageDraw,ImageFont
import numpy as np
out,s,*R=sys.argv[1:]; s=float(s); g=[]; f=ImageFont.truetype('arial.ttf',13)
def fit():
    a=np.asarray(Image.open('references/front-view.png').convert('L'),float); b=Image.open('references/front.png').convert('L'); best=(1e9,)
    A=a[200:760,150:345]
    for k in np.arange(1.135,1.168,.003):
        c=np.asarray(b.resize((round(b.width/k),round(b.height/k)),3),float)
        for dy in range(-25,60):
            for dx in range(60,150,1) if best[0]>1e8 else range(best[2]-4,best[2]+5):
                q=c[200+dy:760+dy:4,150+dx:345+dx:4]
                if q.shape!=A[::4,::4].shape: continue
                e=np.abs(q-A[::4,::4]).mean()
                if e<best[0]: best=(e,k,dx,dy)
    return best
for r in R:
    v,q=r.split(':'); x0,y0,x1,y1=map(float,q.split(','))
    if v=='big':
        try: e,k,dx,dy=map(float,open('references/front.fit').read().split())
        except OSError: e,k,dx,dy=fit(); open('references/front.fit','w').write(f'{e} {k} {dx} {dy}'); print('fit',e,k,dx,dy)
        i=Image.open('references/front.png').convert('RGB'); box=((x0+dx)*k,(y0+dy)*k,(x1+dx)*k,(y1+dy)*k)
    else: i=Image.open(f'references/{v}-view.png').convert('RGB'); box=(x0,y0,x1,y1)
    i=i.resize((round((x1-x0)*s),round((y1-y0)*s)),Image.LANCZOS,box=box); d=ImageDraw.Draw(i,'RGBA')
    for x in range(int(-(-x0//5)*5),int(x1)+1,5): X=(x-x0)*s; d.line((X,0,X,i.height),(0,90,255,120 if x%10==0 else 45)); x%10==0 and d.text((X+2,1),str(x),(0,0,200),font=f)
    for y in range(int(-(-y0//5)*5),int(y1)+1,5): Y=(y-y0)*s; d.line((0,Y,i.width,Y),(0,90,255,120 if y%10==0 else 45)); y%10==0 and d.text((1,Y+1),str(y),(0,0,200),font=f)
    g.append(i)
W=Image.new('RGB',(sum(i.width+8 for i in g),max(i.height for i in g)),'white'); x=0
for i in g: W.paste(i,(x,0)); x+=i.width+8
W.save('renders/'+out); print(W.size)
