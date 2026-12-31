# Tracing grids: part of a view of the body sheet, enlarged, with a line every 5 px (bold every 10, numbered). python tgrid.py out.png scale view x0 y0 x1 y1 [view x0 y0 x1 y1 ...]
import sys,os; from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__)); out,k,*r=sys.argv[1:]; k=int(k); f=ImageFont.truetype('arial.ttf',13); g=[]
for j in range(0,len(r),5):
    v=r[j]; x0,y0,x1,y1=map(int,r[j+1:j+5]); i=Image.open(f'{H}/references/{v}-view.png').convert('RGB').crop((x0,y0,x1,y1)).resize(((x1-x0)*k,(y1-y0)*k),Image.LANCZOS).convert('RGBA'); o=Image.new('RGBA',i.size); d=ImageDraw.Draw(o)
    for x in range(-(-x0//5)*5,x1,5): d.line([((x-x0)*k,0),((x-x0)*k,i.height)],fill=(0,120,255,170 if x%10==0 else 70))
    for y in range(-(-y0//5)*5,y1,5): d.line([(0,(y-y0)*k),(i.width,(y-y0)*k)],fill=(0,120,255,170 if y%10==0 else 70))
    i=Image.alpha_composite(i,o); d=ImageDraw.Draw(i)
    for x in range(-(-x0//10)*10,x1,10): d.text(((x-x0)*k+2,1),str(x),fill=(0,0,0),font=f,stroke_width=2,stroke_fill='white')
    for y in range(-(-y0//10)*10,y1,10): d.text((1,(y-y0)*k+1),str(y),fill=(0,0,0),font=f,stroke_width=2,stroke_fill='white')
    g.append(i.convert('RGB'))
W=Image.new('RGB',(sum(i.width+10 for i in g),max(i.height for i in g)),'white'); x=0
for i in g: W.paste(i,(x,0)); x+=i.width+10
W.save(f'{H}/renders/{out}'); print(out,W.size)
