# Drawing beside model at one scale, labelled: front, side, back -> renders/compare.png (for the user); and the shoes close up -> renders/z_feet.png
from PIL import Image,ImageDraw,ImageFont
g=[Image.open(f'renders/build/feet_{v}.png').convert('RGBA') for v in('q1','q2','q3','q4')]
W=Image.new('RGBA',(sum(i.width for i in g),700),'white'); x=0
for i in g: W.alpha_composite(i.crop((0,350,i.width,1050)),(x,0)); x+=i.width
W.convert('RGB').save('renders/z_feet.png')
f=ImageFont.truetype('arial.ttf',30); C=dict(front=247,side=255,back=254); g=[]
def m(p,w):
    i=Image.open(p).convert('RGBA'); s=i.width/512; c=Image.new('RGBA',i.size,(232,232,232,255)); c.alpha_composite(i); return c.convert('RGB').crop((int(i.width/2-w*s),int((5-1005+493)*s+i.height/2),int(i.width/2+w*s),int((1020-1005+493)*s+i.height/2)))
for v,w in(('front',190),('side',120),('back',190)):
    for i in(Image.open(f'references/{v}-view.png').convert('RGB').crop((C[v]-w,5,C[v]+w,1020)),m(f'renders/build/{v}.png',w)): g.append(i.resize((round(1300*2*w/1015),1300),3))
W=Image.new('RGB',(sum(i.width+6 for i in g),1350),'white'); x=0; q=ImageDraw.Draw(W)
for n,i in enumerate(g): W.paste(i,(x,50)); q.text((x+10,8),'Drawing' if n%2==0 else 'Model',(0,0,0),font=f); x+=i.width+6
W.save('renders/compare.png')
