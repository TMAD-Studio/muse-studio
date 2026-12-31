# Close-ups for the user: the drawing beside the model at one scale, four regions -> renders/closeups.png. Run after whole.sh.
from PIL import Image,ImageDraw,ImageFont
f=ImageFont.truetype('arial.ttf',28); C=dict(front=247,side=255,back=254)
def m(v,b):
    i=Image.open(f'renders/build/{v}.png').convert('RGBA'); s=i.width/512; c=Image.new('RGBA',i.size,(232,232,232,255)); c.alpha_composite(i); X=lambda x:(x-C[v])*s+i.width/2; Y=lambda y:(y-1005+493)*s+i.height/2
    return c.convert('RGB').crop(tuple(int(q) for q in(X(b[0]),Y(b[1]),X(b[2]),Y(b[3]))))
rows=[]
for v,b,n in(('front',(150,215,344,400),'Bodice'),('side',(195,215,315,400),'Bodice and arm, side'),('front',(125,375,369,545),'Belt and shorts'),('side',(180,350,300,545),'Wrist and hip'),('front',(125,600,250,800),'Knee'),('side',(195,850,325,1015),'Shoe')):
    H=720; W_=round(H*(b[2]-b[0])/(b[3]-b[1])); a=[Image.open(f'references/{v}-view.png').convert('RGB').crop(b),m(v,b)]; o=Image.new('RGB',(2*W_+6,H+40),'white')
    for k,i in enumerate(a): o.paste(i.resize((W_,H),3),(k*(W_+6),40))
    ImageDraw.Draw(o).text((8,5),n+': drawing, model',(0,0,0),font=f); rows.append(o)
L=[rows[:2]+[rows[4]],[rows[2],rows[3],rows[5]]]; w=max(sum(i.width+20 for i in r) for r in L); S=Image.new('RGB',(w,2*780),'white')
for y,r in enumerate(L):
    x=0
    for i in r: S.paste(i,(x,y*780)); x+=i.width+20
S.save('renders/closeups.png'); print(S.size)
