# The hair ties, drawing above and model below at one scale and place -> renders/acc.png ("grid": with lines to measure by). From the pictures of shots.sh (renders/build/h_*.png).
import sys; from PIL import Image,ImageDraw
def B(p): i=Image.open(p).convert('RGBA'); b=Image.new('RGB',i.size,(232,232,232)); b.paste(i,(0,0),i); return b
V=(('front','h_front',542,240,60),('q_right','h_q_right',620,280,60),('right','h_right',638,330,60),('q_left','h_q_left',464,540,60),('back','h_back',542,240,60)); N=320; k=1.49; W=Image.new('RGB',(2500,1000))
for i,(r,m,cx,x0,y0) in enumerate(V):
    a=Image.open(f'references/head-{r}.png').convert('RGB').crop((x0,y0,x0+N,y0+N)).resize((500,500),3); b=B(f'renders/build/{m}.png').crop([int(round(q)) for q in(480+(x0-cx)*k,557+(y0-383)*k,480+(x0+N-cx)*k,557+(y0+N-383)*k)]).resize((500,500),3)
    for j,p in enumerate((a,b)):
        d=ImageDraw.Draw(p); [d.line([(q*500/N,0),(q*500/N,500)],fill=(90,140,200)) or d.line([(0,q*500/N),(500,q*500/N)],fill=(90,140,200)) for q in range(0,N,40) if "grid" in sys.argv]; W.paste(p,(i*500,j*500))
W.save('renders/acc.png')
