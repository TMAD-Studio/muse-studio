# Enlarged pieces of the drawings with a 10 px grid: python crop.py out.png scale view:x0,y0,x1,y1 ...
import sys; from PIL import Image,ImageDraw
o,k,*R=sys.argv[1:]; k=int(k); g=[]
for r in R:
    v,b=r.split(':'); x0,y0,x1,y1=map(int,b.split(',')); i=Image.open(f'references/{v}-view.png').convert('RGB').crop((x0,y0,x1,y1)).resize(((x1-x0)*k,(y1-y0)*k),3); d=ImageDraw.Draw(i)
    for x in range(-(-x0//10)*10,x1,10): d.line([((x-x0)*k,0),((x-x0)*k,i.height)],(0,150,255) if x%50 else (255,0,255)); d.text(((x-x0)*k+2,1),str(x),(0,0,255))
    for y in range(-(-y0//10)*10,y1,10): d.line([(0,(y-y0)*k),(i.width,(y-y0)*k)],(0,150,255) if y%50 else (255,0,255)); d.text((1,(y-y0)*k+1),str(y),(0,0,255))
    g.append(i)
W=Image.new('RGB',(sum(i.width+8 for i in g),max(i.height for i in g)),'white'); x=0
for i in g: W.paste(i,(x,0)); x+=i.width+8
W.save('renders/'+o); print(W.size)
