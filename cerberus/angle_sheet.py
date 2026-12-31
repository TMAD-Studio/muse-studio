# The head at in-between angles: turntable frame above, model below -> renders/angles.png. The video turns unevenly, so the frames are only roughly the same angle.
import os,av; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); BG=(232,232,232); fr=[f.to_image() for f in av.open(H+'/references/turntable-head.mp4').decode(video=0)]; N=420
V=(('t12',7),('t25',13),('t50',28),('t62',31),('t75',36),('l72',99),('l55',107),('l20',117)); W=Image.new('RGB',(len(V)*N,2*N),BG)
for i,(n,k) in enumerate(V):
    f=fr[min(k,len(fr)-1)]; W.paste(f.crop((165,0,635,470)).resize((N,N),Image.LANCZOS),(i*N,0)); p=f'{H}/renders/build/{n}.png'
    if os.path.exists(p): r=Image.open(p).resize((N,N),Image.LANCZOS); W.paste(r,(i*N,N),r)
W.save(H+'/renders/angles.png')
