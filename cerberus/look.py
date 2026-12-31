# Drawing and model side by side at one scale, no overlay: renders/likeness.png (heads) and renders/tails.png (whole tails). Judge the likeness here; lines that match in the overlay don't make a likeness.
import os; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); BG=(232,232,232); n=760
def L(p): i=Image.open(p).convert('RGBA'); b=Image.new('RGB',i.size,BG); b.paste(i,(0,0),i); return b
V=[('front',542,330),('q_right',620,302),('right',638,322),('q_left',490,313)]; W=Image.new('RGB',(4*n,2*n),BG)
for k,(v,cx,cy) in enumerate(V): W.paste(L(f'{H}/references/head-{v}.png').crop((cx-240,cy-210,cx+240,cy+270)).resize((n,n),Image.LANCZOS),(k*n,0)); m=L(f'{H}/renders/build/h_{v}.png'); q=m.width/640; W.paste(m.crop([int(c*q) for c in(80,110,560,590)]).resize((n,n),Image.LANCZOS),(k*n,n))
W.save(H+'/renders/likeness.png'); W=Image.new('RGB',(6*500,740),BG)
for k,v in enumerate(('front','side','back')):
    for j,p in enumerate((f'{H}/references/{v}-view.png',f'{H}/renders/build/{v}.png')): i=L(p).resize((512,1024),Image.LANCZOS); W.paste(i.crop((6,0,506,740)),((2*k+j)*500,0))
W.save(H+'/renders/tails.png')
W=Image.new('RGB',(4*560,1400),BG)
for k,(p,b) in enumerate(((f'{H}/references/front-view.png',(540,60,1024,1460)),(f'{H}/renders/build/front.png',(540,60,1024,1460)),(f'{H}/references/side-view.png',(80,60,620,1460)),(f'{H}/renders/build/side.png',(80,60,620,1460)))): W.paste(L(p).resize((1024,2048),Image.LANCZOS).crop(b),(k*560,0))
W.save(H+'/renders/tails_close.png')
