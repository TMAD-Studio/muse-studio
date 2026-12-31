# Drawing above, model below, enlarged with a grid in sheet px from the centre line and the sheet's rows: renders/eye_grid_<view>.png. For measuring the eyes, nose and mouth. Needs renders/build/c_*.png.
import os,sys; from PIL import Image,ImageDraw,ImageFont
H=os.path.dirname(os.path.abspath(__file__)); F=ImageFont.truetype('arial.ttf',17); S=11
V=dict(front=('c_front',542,0),q_right=('c_q',620,-28),right=('c_right',638,-16),q_left=('c_ql',490,-13)); B=dict(front=(-112,112),q_right=(-60,125),right=(15,165),q_left=(-125,60))
def grid(q,x0,r0):
    d=ImageDraw.Draw(q,'RGBA')
    for x in range(x0-x0%5,x0+q.width//S+1,5): d.line([((x-x0)*S,0),((x-x0)*S,q.height)],fill=(0,110,255,200 if x%10==0 else 70)); (x%10==0) and d.text(((x-x0)*S+2,0),str(x),fill=(0,0,200),font=F)
    for r in range(r0-r0%5,r0+q.height//S+1,5): d.line([(0,(r-r0)*S),(q.width,(r-r0)*S)],fill=(0,110,255,200 if r%10==0 else 70)); (r%10==0) and d.text((1,(r-r0)*S+1),str(r),fill=(0,0,200),font=F)
    return q
for v in sys.argv[1:] or V:
    n,cx,dy=V[v]; x0,x1=B[v]; r0,r1=(int(a) for a in os.environ.get('ROWS','328,472').split(',')); w,h=(x1-x0)*S,(r1-r0)*S; im=Image.open(f'{H}/references/head-{v}.png').convert('RGB'); a=im.crop((cx+x0,r0+dy,cx+x1,r1+dy)).resize((w,h),Image.BICUBIC)
    m=Image.open(f'{H}/renders/build/{n}.png'); bg=Image.new('RGB',m.size,(232,232,232)); bg.paste(m,(0,0),m); k=m.width/(1.24/.39*108); c=518-(8.66-8.26)/.39*108; b=bg.transform((w,h),Image.AFFINE,(k/S,0,m.width/2+x0*k,0,k/S,m.height/2+(r0-c)*k),Image.BICUBIC)
    W=Image.new('RGB',(w,2*h+10)); W.paste(grid(a,x0,r0),(0,0)); W.paste(grid(b,x0,r0),(0,h+10)); W.save(f'{H}/renders/eye_grid_{v}.png')
