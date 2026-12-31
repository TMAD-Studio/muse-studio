# Rows of views: python grid.py out.png row_height "view view" "view view" -> renders/out.png
import sys,os; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); n,h,*R=sys.argv[1:]; h=int(h); W=[]
for r in R:
    g=[]
    for v in r.split(): i=Image.open(f'{H}/renders/build/{v}.png').convert('RGBA'); b=Image.new('RGBA',i.size,(232,232,232,255)); b.alpha_composite(i); g.append(b.convert('RGB').resize((round(h*i.width/i.height),h),3))
    W.append(g)
o=Image.new('RGB',(max(sum(i.width+6 for i in g) for g in W),(h+6)*len(W)),'white')
for y,g in enumerate(W):
    x=0
    for i in g: o.paste(i,(x,y*(h+6))); x+=i.width+6
o.save(f'{H}/renders/{n}'); print(n,o.size)
