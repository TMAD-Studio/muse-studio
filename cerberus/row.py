# Views side by side, cut to the figure: python row.py out.png height view ... -> renders/out.png
import sys,os; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); n,h,*v=sys.argv[1:]; h=int(h); I=[Image.open(f'{H}/renders/build/{q}.png').convert('RGBA') for q in v]; B=[i.getchannel('A').point(lambda a:255*(a>8)).getbbox() for i in I]; t=min(b[1] for b in B)-8; e=max(b[3] for b in B)+8; g=[]
for i,b in zip(I,B): c=Image.new('RGBA',i.size,(232,232,232,255)); c.alpha_composite(i); c=c.crop((max(b[0]-12,0),max(t,0),min(b[2]+12,i.width),min(e,i.height))); g.append(c.convert('RGB').resize((round(h*c.width/c.height),h),3))
W=Image.new('RGB',(sum(i.width for i in g),h),(232,232,232)); x=0
for i in g: W.paste(i,(x,0)); x+=i.width
W.save(f'{H}/renders/{n}'); print(n,W.size)
