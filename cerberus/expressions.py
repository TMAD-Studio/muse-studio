# Expressions of Cerberus, run by rig.py on the approved file. Uses head.py's own drawing code (its text, with a few places opened up), so the neutral face stays exactly the approved one.
# Every expression is drawn apart for the front, both 45 degrees, just past them (6, 7) and the side: one shape key for the front, plus one correction per view.
import time; T0=time.time()
from mathutils.bvhtree import BVHTree
FN=dict(np=np,math=math,Vector=Vector,BVHTree=BVHTree,ss=ss,TAU=2*math.pi,toon=lambda*a,**k:None,flat=lambda*a,**k:None,HERE=HERE)
src=open(HERE+'/lib.py',encoding='utf8').read(); part=lambda s,a,b:s[s.index(a):s.index(b,s.index(a))]; exec(part(src,'def lin(h):','def coll(n)')+part(src,'class M:','def flat('),FN)
src=open(HERE+'/head.py',encoding='utf8').read(); i=src.index("VN=((1,"); src=src[:src.index('\n',i)+1]
def swap(a,b,n=1):
    global src
    assert src.count(a)==n,(src.count(a),a); src=src.replace(a,b)
swap("def paint(v,mid=False):","def paint(v,mid=False,eye=None,mouth=None,brow=None):")
swap("near=mid and E is NEAR_; E=MID_ if near else E","near=mid and E is NEAR_; E=MID_ if near else E; E,ip_=EYE(E,v,s,eye)")
swap("putx","",0); swap("g_=1 if E['UT'][-1][0]>E['UT'][0][0] else -1; hs[0]=s if v==0","ip=(lambda a,b,o:put(*ip_(a,b),o)); il=(lambda a,b,o:put(*ip_(a,b,1),o)); g_=1 if E['UT'][-1][0]>E['UT'][0][0] else -1; hs[0]=s if v==0")
swap("P.grid([[put(a+(b-a)*k/17,r,.028)","P.grid([[ip(a+(b-a)*k/17,r,.028)"); swap("P.grid([[put(c[0]+g_*k","P.grid([[ip(c[0]+g_*k"); swap("stroke(put,rim,","stroke(ip,rim,"); swap("stroke(put,E['LD']","stroke(il,E['LD']"); swap("stroke(put,E['CO']","stroke(il,E['CO']")
swap("stroke(put,E['BR'],","stroke(put,BROWS(E['BR'],brow,s),")
swap("    if v==0: stroke(lambda a,b,o:onview(0,1,a,b,o),mp,mw","    if mouth: hs[0]=-1 if v==3 else 1; stroke(lambda a,b,o:mput(v,a,b,o),*mline(v,mouth),.028,lin('6a342c'),42)\n    elif v==0: stroke(lambda a,b,o:onview(0,1,a,b,o),mp,mw")

# ---------- eyes: closed along a soft arc between the corners; what the lids cover is pushed onto the lid line, not squeezed
SHUT=[float(q) for q in os.environ.get('SHUT','.95,.55,.30').split(',')]                                   # how far down the lid goes (1: the lowest point of the open eye), depth of the arc, and its most for the width of the eye
def EYE(E,v,s,k):
    "k: dict(blink=0..1, happy=0/1, wide=0/1, x=-1..1 (her left +), z=-1..1 (up +), side=-1/1: only that eye)"
    if not k or k.get('side',s)!=s: return E,lambda a,b,m=0:(a,b)
    E=dict(E); up=np.array(E['UP'],float); lo=np.array(E['LO'],float); f=lambda q:FN['crom'](q,200); U,L=f(up),f(lo); srt=lambda q:q[np.argsort(q[:,0])]; U,L=srt(U),srt(L); (x0,y0),(x1,y1)=up[0],up[-1]; X0,X1=min(x0,x1),max(x0,x1)
    u=lambda x:np.interp(x,U[:,0],U[:,1]); l=lambda x:np.interp(x,L[:,0],L[:,1]); t=lambda x:np.clip((x-x0)/(x1-x0),0,1); line=lambda x:y0+(y1-y0)*t(x); D0=float((L[:,1]-line(L[:,0])).max()); D=min(D0,.42*(X1-X0)); bow=lambda x:(4*t(x)*(1-t(x))); arc=min(SHUT[1]*D0,SHUT[2]*(X1-X0))
    b=k.get('blink',0) or k.get('happy',0); shut=(lambda x:line(x)+D*(.30-.72*bow(x)**.85)) if k.get('happy') else (lambda x:line(x)+SHUT[0]*D0-arc*(1-bow(x)**.95))          # shut, the lash lies on the lower lid in every view; a narrow eye gets a flatter arc, not a higher one
    dz=-k.get('z',0)*5.; w=k.get('wide',0); lid=((dz*.45 if dz>0 else dz*.3)-w*4.2)*(1-b); low=((dz*.12 if dz>0 else 0)+w*.8)*(1-b)
    # the inner tip of the lash (t below .14) lies down as the eye closes, or it stands up as a hook
    u2=lambda x:u(x)+(shut(x)-u(x))*b+lid*bow(x)**.6; l2=lambda x:np.maximum(l(x)+(shut(x)-l(x))*b+low*bow(x)**.6,u2(x)); thin=1-.34*b
    lash=lambda q:[(x,float(u2(x)+(y-u(x))*(thin-.55*b*(1-min(t(x)/.14,1))))) for x,y in q]; E['UT']=lash(E['UT']); E['LL']=lash(E['LL']); E['UP']=[(x,float(u2(x))) for x,_ in E['UP']]; E['LO']=[(x,float(l2(x)) if X0<=x<=X1 else y) for x,y in E['LO']]
    E['CR']=[(x,float(y+(u2(x)-u(x))*(.30 if b else .8))) for x,y in E['CR']]
    dx=k.get('x',0)*{0:s*7.,1:-s*3.,2:5.2,3:-5.2}[v]
    if w:                                                                         # the raised lid shows the top of the iris: a full, slightly smaller oval
        q=np.array(E['IR']); n=len(q); cy=(q[0,0]+q[-1,0])/2+1; h=(q[-1,0]-q[0,0])/2*.98; m=np.abs(q[:,1]-q[:,2]).argmax(); cx=(q[m,1]+q[m,2])/2; a_=(q[m,2]-q[m,1])/2*.90; th=np.pi*(np.arange(n)+.35)/(n-.3); E['IR']=[(cy-h*math.cos(z),cx-a_*math.sin(z),cx+a_*math.sin(z)) for z in th]
    def ip(x,y,m=0):
        if m and b>.9: c=min(max(x,X0+.2),X1-.2); return c,float(l2(c))                  # quite shut it folds into the lash
        if m: return x,max(y+float(l2(x)-l(x))-1.2*b,float(u2(x)))                       # the line under the eye belongs to the lid: it does not go along with the gaze, or it lies across the white
        x=x+dx; y=y+dz; c=min(max(x,X0+.2),X1-.2)
        if x!=c: x=c
        return x,min(max(y,float(u2(x))-(3. if not b else 0)*bow(x)),float(l2(x))+(.4 if not b else 0))
    return E,ip
BRW={'Brows up':[-10,-11,-12,-12.5,-12,-11,-9],'Brows angry':[11,9.5,6,1.5,-3,-5.5,-6],'Brows sad':[-13,-10,-6,-1.5,3,6,7.5],'Brow down':[8.5,8.5,8,7.5,7,6.5,6]}
def BROWS(q,n,s=0):
    if isinstance(n,tuple): n=n[0] if n[1]==s else None                                # (name, side): only that brow
    return [(x+(1.5 if n=='Brows sad' else 0)*0,y+d) for (x,y),d in zip(q,BRW[n])] if n else q
JAW={'Mouth A':1.,'Mouth O':.7,'Mouth E':.45,'Grin':.35,'Mouth U':.15}                  # how far the chin goes with each mouth
# ---------- mouth: half width in 22 px, corner row, rise of the upper lip, drop of the lower, their exponents, teeth, tongue. Drawn from her right (-1) to her left (+1)
OPEN_M={'Mouth A':(.74,462.5,2.5,19,.60,.55,3.6,.42),'Mouth I':(.98,462.5,.5,8,1.,.7,4.6,0),'Mouth U':(.36,466,3.5,4.5,.5,.5,0,0),'Mouth E':(.80,463,1.5,11.5,.8,.6,3.6,.35),'Mouth O':(.46,464.5,6.5,12,.5,.5,0,.34),'Grin':(1.10,459.5,-5,14.5,1.,.68,4.6,.42)}
LINE_M={'Smile':([(-1.12,459.6),(-.75,463.6),(-.35,465.8),(0,466.3),(.35,465.8),(.75,463.6),(1.12,459.6)],[.3,.95,1.,.8,1.,.95,.3]),'Frown':([(-.86,469.6),(-.58,466.4),(-.28,464.6),(0,464.1),(.28,464.6),(.58,466.4),(.86,469.6)],[.3,.9,1.,.8,1.,.9,.3])}
REST=[(-1.,464.6),(-.6364,465),(-.318,464.6),(0,464.2),(.318,464.6),(.6364,465),(1.,464.6)]
def mpx(v,u,r):
    "mouth place -> that view's drawing"
    if v==0: return u*22,r
    if v==1: return u*22,r+.8
    q=u if v==2 else -u; return 67+11.7*q-5.3*q*q,r+2-.7*q
XO=[0.]                                                                               # a little more room over the skin for a mouth that moves the chin
def mput(v,a,b,o):
    if v!=1: return FN['onview'](v,1,a,b,o+(.016+.7*XO[0])*(v>1))
    back=FN['mid'](FN['Z'](b))-FN['mid'](FN['Z'](465.4)); return FN['onview'](1,-1 if a<0 else 1,115-abs(a)-max(back,-.02)*FN['PX']-2.2,b,(.046+XO[0])*min(1,.12+abs(a)/9)+max(0,o-.012)*.8)      # the middle stays close to the face, or it sticks out past the lips at 60 degrees; the rest is lifted a little more, or the skin comes through between two views; from the side it follows the outline of lip and chin
def lips(n):
    u=np.sin(np.linspace(-math.pi/2,math.pi/2,44)); q=np.maximum(0,1-u*u)
    if n in OPEN_M: w,y,a,d,e,f,tt,ts=OPEN_M[n]; up=np.stack([w*u,y-a*q**e],1); lo=np.stack([w*u,y+d*q**f],1); gap=lo[:,1]-up[:,1]; th=np.minimum(tt*np.minimum(1,q*4),gap*.8); return up,lo,th,gap*ts*np.sqrt(np.maximum(0,1-(u/.74)**2))
    c=FN['crom'](LINE_M[n][0] if n else REST,44); return c,c,np.zeros(44),np.zeros(44)
def mline(v,n):
    if n in LINE_M: p,w=LINE_M[n]
    else: up=lips(n)[0]; p=[tuple(up[i]) for i in(0,1,2,4,7,11,16,22,27,32,36,39,41,42,43)]; w=[.55,.75,.95]+[1.05]*9+[.95,.75,.55]
    return [mpx(v,u,r) for u,r in p],w
def inside(v,n,m=None):
    "The inside of the mouth, a part of its own: dark, tongue, teeth, lower lip line. Shut it lies folded up in the lip line."
    XO[0]=.012*JAW.get(n,0); up,lo,th,tg=lips(n); tg=np.minimum(tg,np.maximum(0,lo[:,1]-up[:,1]-th)); G=FN['HM'](); L=FN['lin']; pt=lambda c,o:[mput(v,*mpx(v,u,r),o) for u,r in c]; mix=lambda a,b,k:a+(b-a)*k; low=lambda c,d:np.stack([c[:,0],c[:,1]+d],1); o=1 if n in OPEN_M else 0
    def sheet(a,b,off,col,k=9): G.grid([[p[i] for p in rows] for rows in [[pt(mix(a,b,j/(k-1)),off) for j in range(k)]] for i in range(44)],L(col),closed=False)
    sheet(up,low(up,th),.012,'fff6ee'); sheet(low(up,th),low(lo,-tg),.012,'6f2a30'); sheet(low(lo,-tg),lo,.012,'cf6f68');       # teeth, dark, tongue lie side by side: stacked, they came through each other between two views
    w=np.interp(np.linspace(0,1,44),[0,.12,.5,.88,1],[.2,.75,.9,.75,.2])*o; sheet(low(lo,-w),low(lo,w),.020,'6a342c',2); return G
exec(src,FN); FN.update(EYE=EYE,BROWS=BROWS,mput=mput,mline=mline); paint=FN['paint']; soft=FN['soft']; SC,OFF=FN['SC'],FN['OFF']
fp=D_['Face paint']; kd=lambda o,n:(lambda a:(o.data.shape_keys.key_blocks[n].data.foreach_get('co',a),(a.reshape(-1,3)-OFF)/SC)[1])(np.empty(len(o.data.vertices)*3))
HAIR_=[[BVHTree.FromPolygons([Vector(p) for p in kd(o,n)],[tuple(f.vertices) for f in o.data.polygons]) for o in(D_['Fringe'],D_['Side locks'])] for n in('Basis',KEYS[1],KEYS[2],KEYS[3])]
def push(g,v,s):
    "How far every step of a brow has to come forward to lie over the fringe (over_hair in hair.py), and which way that is."
    y_=math.radians(38); d=np.array([(0,-1,0),(s,0,0),(-math.sin(y_),-math.cos(y_),0),(math.sin(y_),-math.cos(y_),0)][v],float); need=np.zeros(44)
    for i in range(44):
        for q in g[i]:
            for t in HAIR_[v]:
                h=t.ray_cast(Vector(q+d*1.1),Vector(-d),1.1)[3]
                if h is not None: need[i]=max(need[i],1.1-h+.022)
    w=np.pad(need,3,'edge'); w=np.array([w[i:i+7].max() for i in range(44)]); w=np.convolve(np.pad(w,3,'edge'),np.ones(7)/7,'valid'); return np.maximum(w,need),d
def jaw(p):
    "The way of every point when the jaw drops: it turns about a point before the ear and slides a little forward, or the chin sinks into the neck. Nothing above the mouth."
    q=p*SC+OFF; y,z=q[:,1],q[:,2]; sm=lambda x:(lambda c:c*c*(3-2*c))(np.clip(x,0,1)); w=sm((8.475-z)/.20)*sm((-.02-y)/.22); d=np.zeros_like(q); d[:,1]=(8.55-z)*JW-.010; d[:,2]=(y+.05)*JW; return d*w[:,None]/SC
JW=float(os.environ.get('JAW','.075'))
def states_(**k):
    "The face as drawn in every pure view: 0 front, 1 side, 2 3 45 degrees, 6 7 past them; 8 only what holds the nose. (face paint, inside of the mouth)"
    R={}
    for v in range(4):
        p=np.array(paint(v,**k).v,float); mo=list(FN['MO']); bw=list(FN['BROW'])
        if k.get('brow') is not None or not k:
            for b,s in bw:
                g=p[b:b+176].reshape(44,4,3); w,d=push(g,v,s); p[b:b+176]=(g+w[:,None,None]*d).reshape(-1,3)
        m_=np.array(inside(v,k.get('mouth')).v,float); R[v]=(p,m_+JAW.get(k.get('mouth'),0)*jaw(m_))
    for v,m in((2,6),(3,7)):
        q=np.array(paint(v,True,**k).v,float) if k.get('eye') or not k else R[v][0].copy(); q[mo[0]:]=R[v][0][mo[0]:]; b=q[mo[0]:mo[1]].copy(); q=soft(q,{2:1,3:-1}[v]); q[mo[0]:mo[1]]=b; R[m]=(q,soft(R[v][1],{2:1,3:-1}[v]))
    R[8]=tuple(soft(x,0)-x for x in R[1]); return R,mo,bw
import hashlib,pickle
CF=HERE+'/renders/rig/faces.cache'; SG=hashlib.sha1(b''.join(open(HERE+'/'+f,'rb').read().split(b'# ---------- shape'+b' keys')[0] for f in('expressions.py','head.py','lib.py'))+repr((SHUT,JW)).encode()).hexdigest(); CA={}          # worked-out faces, kept until one of these files changes
try: CA=pickle.load(open(CF,'rb')); CA=CA if CA.get('sig')==SG else {}
except (OSError,EOFError,pickle.UnpicklingError): pass
CA['sig']=SG
def states(**k):
    n=repr(k)
    if n not in CA: CA[n]=states_(**k)
    return CA[n]
N0,MO_,BW_=states(); base=kd(fp,'Basis'); chk=[np.abs(N0[v][0]-kd(fp,n)).max() for v,n in((0,'Basis'),(1,KEYS[1]),(2,KEYS[2]),(3,KEYS[3]))]; assert max(chk)<2e-4,('the neutral face is not the approved one',chk)
# ---------- the inside of the mouth: a new part with the same view shapes
g_=inside(0,None); me=bpy.data.meshes.new('Mouth'); me.from_pydata([tuple(p) for p in N0[0][1]*SC+OFF],[],g_.f); a_=me.color_attributes.new('Col','FLOAT_COLOR','POINT'); a_.data.foreach_set('color',np.hstack([np.array(g_.c),np.ones((len(g_.c),1))]).ravel()); me.polygons.foreach_set('use_smooth',[True]*len(me.polygons)); me.materials.append(fp.data.materials[0])
mth=bpy.data.objects.new('Mouth',me); fp.users_collection[0].objects.link(mth); mth.parent=rig; mth.visible_shadow=False; mth.vertex_groups.new(name='DEF-head').add(range(len(me.vertices)),1.,'REPLACE'); q=mth.modifiers.new('Armature','ARMATURE'); q.object=rig; mth.shape_key_add(name='Basis')
def key(o,name,co_): q=o.shape_key_add(name=name,from_mix=False); q.data.foreach_set('co',(np.asarray(co_)*SC+OFF).ravel()); q.value=0; return q
M0=N0[0][1]
for i,c in((1,N0[1][1]),(2,N0[2][1]),(3,N0[3][1]),(6,M0+N0[6][1]-N0[2][1]),(7,M0+N0[7][1]-N0[3][1]),(8,M0+N0[8][1])): key(mth,KEYS[i],c)
# ---------- shape keys
EXPR=[]                                                                                # (shape key, expression, view or 0): rig.py drives them
def expression(n,rel=None,**k):
    "rel: drawn as an addition to that state, not to the neutral face"
    E_,_,_=states(**k); N_=states(**rel)[0] if rel else N0
    for j,(o,b0) in enumerate(((fp,base),(mth,M0))):
        d={v:E_[v][j]-N_[v][j] for v in E_}
        if j==0 and 'eye' not in k:
            for c in d.values(): c[:MO_[0]]=0                                                # and the eyes keep theirs: past 45 degrees a brow or mouth is worked out on the eye of 45, which put a wedge beside a shut eye
        if j==0 and 'brow' not in k:
            for c in d.values(): c[MO_[0]:MO_[1]]=0                                        # the brows stay where they lie, on the fringe
        for v,c in((0,d[0]),(1,d[1]-d[0]),(2,d[2]-d[0]),(3,d[3]-d[0]),(6,d[6]-d[2]),(7,d[7]-d[3]),(8,d[8])):
            if np.abs(c).max()>4e-4: EXPR.append((key(o,n if v==0 else f'{n} | {KEYS[v]}',b0+c),n,v))
for s_,L_ in((-1,'right'),(1,'left')):
    for n,k in(('Blink half',dict(blink=.5)),('Blink',dict(blink=1.)),('Happy',dict(happy=1.)),('Wide',dict(wide=1.)),('Look left',dict(x=1.)),('Look right',dict(x=-1.)),('Look up',dict(z=1.)),('Look down',dict(z=-1.))): expression(f'{n} {L_}',eye=dict(k,side=s_))
    # a look of its own at every stage of the lid, or the iris slides back to the middle while the eye closes
    for st,q in(('half',dict(blink=.5)),('shut',dict(blink=1.)),('happy',dict(happy=1.))):
        for n,k in(('Look left',dict(x=1.)),('Look right',dict(x=-1.)),('Look up',dict(z=1.)),('Look down',dict(z=-1.))): expression(f'{n} {st} {L_}',rel=dict(eye=dict(q,side=s_)),eye=dict(q,**k,side=s_))
    expression(f'Brow down {L_}',brow=('Brow down',s_))
for n in BRW:
    if n!='Brow down': expression(n,brow=n)
for n in[*OPEN_M,*LINE_M]: expression(n,mouth=n)
for s_,L_ in((-1,'right'),(1,'left')):                                                   # past 58 degrees the far eye lies behind the face, but a shut one showed as a fleck beside the bridge of the nose: it draws back into the head
    c=np.zeros_like(base); h_n=MO_[0]//2; c[slice(0,h_n) if s_<0 else slice(h_n,MO_[0]),0]=-s_*.05/SC; assert (np.sign(np.median(base[:h_n,0]))==-1)==True; key(fp,f'Shut far {L_}',base+c)
# towards the camera: two shapes, sideways and forward, mixed by the camera's angle. Nothing moves in the picture, but a brow stays over the fringe while it moves, and an open mouth over the lips, between two drawn views as well
LIP=np.nonzero(np.max([np.abs(states(mouth=n)[0][v][0]-N0[v][0]).max(1) for n in OPEN_M for v in range(4)],0)>1e-3)[0]; LIP=LIP[LIP>=MO_[1]]; print('RIG lip line:',len(LIP),'of',len(base)-MO_[1],'points after the brows')      # not the marks of the nose, which come after it
FORTH={'Brow right':.2,'Brow left':.2,'Mouth':.05}; SETS=[('Brow '+('right' if s<0 else 'left'),fp,base,slice(b,b+176),1) for b,s in BW_]+[('Mouth',fp,base,LIP,1.7),('Mouth',mth,M0,slice(None),np.r_[np.ones(len(M0)-88),np.full(88,1.7)][:,None])]      # the lines of the lips (the last 88 points of the inside are the lower one) before teeth and tongue
FORTH_K=[]
for n,o,b0,w,m in SETS:
    for ax,u in(('x',(1,0,0)),('y',(0,-1,0))): c=b0.copy(); c[w]+=np.array(u)*FORTH[n]/SC*m; q=key(o,f'{n} forth {ax}',c); q.slider_min=-1; FORTH_K.append((q,n,ax))
hd=D_['Head']; kb=kd(hd,'Basis'); key(hd,'Chin',kb+jaw(kb)); print('RIG chin: the view shapes change its way by at most',round(max(float(np.abs(jaw(kd(hd,KEYS[i]))-jaw(kb)).max()) for i in(1,2,3))*SC,4),'of',round(float(np.abs(jaw(kb)).max())*SC,4))
open(CF+'.new','wb').write(pickle.dumps(CA)); os.replace(CF+'.new',CF)
print('RIG face:',len(EXPR),'shapes,',round(time.time()-T0,1),'s')
