# Drawing beside model for one region of the outfit, same scale -> renders/outfit_<region>.png. python outfit_sheet.py arm [extra view ...]
import sys,os,re; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); r,*ex=sys.argv[1:]; BOX=eval(re.search(r"^BOX=(dict\(.*?\)\))\s*#",open(H+'/build.py',encoding='utf8').read(),re.M).group(1)); h=1150; g=[]
def B(p): i=Image.open(p).convert('RGBA'); b=Image.new('RGB',i.size,(232,232,232)); b.paste(i,(0,0),i); return b
for v,b in BOX[r].items(): i=B(f'{H}/renders/build/{r}_{v}.png'); w=round(h*i.width/i.height); g+=[Image.open(f'{H}/references/{v}-view.png').convert('RGB').crop(b).resize((w,h),3),i.resize((w,h),3)]
for e in ex: i=B(f'{H}/renders/build/{e}.png'); g.append(i.resize((round(h*i.width/i.height),h),3))
W=Image.new('RGB',(sum(i.width+6 for i in g),h),'white'); x=0
for i in g: W.paste(i,(x,0)); x+=i.width+6
W.save(f'{H}/renders/outfit_{r}.png'); print(W.size)
