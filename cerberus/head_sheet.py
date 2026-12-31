# Drawings above, model below, drawing's dark lines over the model last, at one scale -> renders/head_compare.png; the face enlarged -> renders/face_compare.png
import os; from PIL import Image
H=os.path.dirname(os.path.abspath(__file__)); BG=(232,232,232); R=H+'/renders/build/'
V=dict(front=(542,330),q_right=(620,302),right=(638,322),back=(541,328),left=(459,326),q_left=(490,313))
def load(p,n): i=Image.open(R+p+'.png'); b=Image.new('RGB',i.size,BG); b.paste(i,(0,0),i); return b.resize((n,n),Image.LANCZOS)
def draw(k,cx,cy,w,n): return Image.open(f'{H}/references/head-{k}.png').crop((cx-w//2,cy-w//2,cx-w//2+w,cy-w//2+w)).resize((n,n),Image.LANCZOS)
def over(d,m): g=d.convert('L').point(lambda v:255 if v<62 else 0); o=Image.blend(m,Image.new('RGB',m.size,'white'),.45); o.paste((0,60,255),(0,0),g); return o
def sheet(items,n,out):
    W=Image.new('RGB',(len(items)*n,3*n),BG)
    for i,(d,m) in enumerate(items):
        for j,p in enumerate((d,m,over(d,m))): W.paste(p,(i*n,j*n))
    W.save(H+'/renders/'+out)
ok=lambda n:os.path.exists(R+n+'.png')
it=[(draw(k,*c,640,480),load('h_'+k,480)) for k,c in V.items() if ok('h_'+k)]
if it: sheet(it,480,'head_compare.png')
F=dict(c_front=('front',542,330),c_q=('q_right',620,302),c_right=('right',638,322),c_ql=('q_left',490,313)); dz=round(.28*277)
it=[(draw(k,x,y+dz,343,700),load(n,700)) for n,(k,x,y) in F.items() if ok(n)]
if it: sheet(it,700,'face_compare.png')
